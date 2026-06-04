# Spotify Downloader

Pobierz dowolny utwór lub playlistę ze Spotify jako MP3, przez przeglądarkę.

## Wymagania lokalne

- Python 3.11+
- FFmpeg zainstalowany i dostępny w PATH

## Uruchomienie lokalnie

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Otwórz http://localhost:8000

---

## Deploy na Render.com

1. Wrzuć projekt na GitHub (publiczne lub prywatne repo)
2. Zaloguj się na [render.com](https://render.com)
3. Kliknij **New → Web Service**
4. Wybierz swoje repo z GitHuba
5. Render automatycznie wykryje `render.yaml` i skonfiguruje wszystko
6. Kliknij **Deploy**

> ⚠️ **Ważne:** Render na darmowym planie usypia serwis po 15 minutach bezczynności.
> Pierwsze żądanie po uśpieniu może zająć ~30 sekund.
> Dla stałej dostępności użyj planu Starter ($7/mies).

---

## FFmpeg na Render

Render.com (Ubuntu) ma FFmpeg dostępny domyślnie — nie trzeba nic dodawać.

---

## Użytkowanie

1. Wejdź na adres swojego serwisu
2. Wklej **Client ID** i **Client Secret** ze [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
3. Wklej link do utworu lub playlisty
4. Kliknij **Pobierz**

Playlista zostanie spakowana do `.zip`.
