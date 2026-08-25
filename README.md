# YouTube Downloader

Application graphique légère permettant de télécharger des vidéos YouTube (jusqu'à 1080p MP4) ou d'en extraire l'audio (MP3).

---

## 👤 Auteur

Développé par **Warren**.

---

## 📋 Prérequis

* **Python 3.7+**
* **Connexion Internet** active.
* **Gestion automatique :** Le script installe lui-même `yt-dlp` s'il est absent. Sous Windows, `ffmpeg` est téléchargé et configuré automatiquement au premier démarrage.

---

## ⚙️ Installation

### Windows & macOS
Rien à installer manuellement, le script gère l'environnement au lancement.

### Linux
Le module graphique `tkinter` et l'outil `ffmpeg` doivent être installés :

* **Ubuntu / Debian / Linux Mint :**
  ```bash
  sudo apt update && sudo apt install -y python3-tk ffmpeg
