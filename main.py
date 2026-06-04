import os
import re
import zipfile
import tempfile
import asyncio
from pathlib import Path

import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import yt_dlp

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")


class DownloadRequest(BaseModel):
    client_id: str
    client_secret: str
    spotify_url: str


def get_spotify_client(client_id: str, client_secret: str):
    try:
        return spotipy.Spotify(auth_manager=SpotifyClientCredentials(
            client_id=client_id,
            client_secret=client_secret
        ))
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Błąd autoryzacji Spotify: {e}")


def extract_id_and_type(url: str):
    match = re.search(r'spotify\.com/(track|playlist)/([A-Za-z0-9]+)', url)
    if not match:
        raise HTTPException(status_code=400, detail="Nieprawidłowy link Spotify. Podaj link do utworu lub playlisty.")
    return match.group(1), match.group(2)


def get_track_query(sp, track_id: str) -> str:
    track = sp.track(track_id)
    return f"{track['name']} {track['artists'][0]['name']}"


def get_playlist_tracks(sp, playlist_id: str) -> list[str]:
    queries = []
    results = sp.playlist_tracks(playlist_id)
    while results:
        for item in results['items']:
            track = item.get('track')
            if track and track.get('name'):
                queries.append(f"{track['name']} {track['artists'][0]['name']}")
        results = sp.next(results) if results['next'] else None
    return queries


def download_to_file(query: str, output_dir: str) -> str | None:
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': f'{output_dir}/%(title)s.%(ext)s',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '320',
        }],
        'quiet': True,
        'no_warnings': True,
        'default_search': 'ytsearch1',
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([f"ytsearch:{query}"])
        files = list(Path(output_dir).glob("*.mp3"))
        return str(files[0]) if files else None
    except Exception as e:
        print(f"Błąd pobierania '{query}': {e}")
        return None


@app.get("/")
def root():
    return FileResponse("static/index.html")


@app.post("/download/track")
async def download_track(req: DownloadRequest):
    sp = get_spotify_client(req.client_id, req.client_secret)
    _, track_id = extract_id_and_type(req.spotify_url)
    query = get_track_query(sp, track_id)

    tmp_dir = tempfile.mkdtemp()
    loop = asyncio.get_event_loop()
    file_path = await loop.run_in_executor(None, download_to_file, query, tmp_dir)

    if not file_path:
        raise HTTPException(status_code=500, detail="Nie udało się pobrać utworu z YouTube.")

    filename = Path(file_path).name

    def iterfile():
        with open(file_path, "rb") as f:
            yield from f
        os.unlink(file_path)

    return StreamingResponse(
        iterfile(),
        media_type="audio/mpeg",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@app.post("/download/playlist")
async def download_playlist(req: DownloadRequest):
    sp = get_spotify_client(req.client_id, req.client_secret)
    _, playlist_id = extract_id_and_type(req.spotify_url)

    try:
        playlist_info = sp.playlist(playlist_id, fields="name")
        playlist_name = re.sub(r'[^\w\s-]', '', playlist_info['name']).strip()
    except Exception:
        playlist_name = "playlist"

    queries = get_playlist_tracks(sp, playlist_id)
    if not queries:
        raise HTTPException(status_code=404, detail="Playlista jest pusta lub nie udało się jej wczytać.")

    tmp_dir = tempfile.mkdtemp()
    loop = asyncio.get_event_loop()

    tasks = [loop.run_in_executor(None, download_to_file, q, tmp_dir) for q in queries]
    results = await asyncio.gather(*tasks)
    downloaded = [r for r in results if r]

    if not downloaded:
        raise HTTPException(status_code=500, detail="Nie udało się pobrać żadnego utworu.")

    zip_path = os.path.join(tmp_dir, f"{playlist_name}.zip")
    with zipfile.ZipFile(zip_path, 'w') as zf:
        for f in downloaded:
            zf.write(f, Path(f).name)
            os.unlink(f)

    def iterzip():
        with open(zip_path, "rb") as f:
            yield from f
        os.unlink(zip_path)

    return StreamingResponse(
        iterzip(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{playlist_name}.zip"'}
    )
