#!/usr/bin/env python3
"""
YouTube Downloader - Interface graphique simple

Pour l'utilisateur final, une seule chose à faire : lancer ce script
(ou double-cliquer sur Installer_et_Lancer.bat sur Windows).
Tout le reste (yt-dlp si absent, ffmpeg) est géré automatiquement,
en arrière-plan, la toute première fois.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import sys
import shutil
import zipfile
import subprocess
import urllib.request

# --- yt-dlp : on s'assure qu'il est installé avant de l'importer ---
try:
    import yt_dlp
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "yt-dlp"])
    import yt_dlp

# Build ffmpeg statique officiel recommandé par ffmpeg.org pour Windows
URL_FFMPEG_WINDOWS = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"

DOSSIER_SCRIPT = os.path.dirname(os.path.abspath(__file__))
DOSSIER_FFMPEG = os.path.join(DOSSIER_SCRIPT, "ffmpeg_local")


class YoutubeDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Downloader")
        self.root.geometry("560x340")
        self.root.resizable(False, False)

        self.dossier_sortie = os.path.join(os.path.expanduser("~"), "Downloads")
        self.chemin_ffmpeg = None

        self.creer_interface()
        self.root.after(200, self.demarrer_verification_ffmpeg)

    def creer_interface(self):
        padding = {"padx": 10, "pady": 6}

        tk.Label(self.root, text="Lien de la vidéo YouTube :", font=("Segoe UI", 10, "bold")).pack(anchor="w", **padding)
        self.entree_url = tk.Entry(self.root, width=70)
        self.entree_url.pack(fill="x", padx=10)

        cadre_dossier = tk.Frame(self.root)
        cadre_dossier.pack(fill="x", **padding)
        tk.Label(cadre_dossier, text="Dossier de destination :").pack(side="left")
        self.label_dossier = tk.Label(cadre_dossier, text=self.dossier_sortie, fg="gray")
        self.label_dossier.pack(side="left", padx=8)
        tk.Button(cadre_dossier, text="Parcourir...", command=self.choisir_dossier).pack(side="right")

        cadre_format = tk.Frame(self.root)
        cadre_format.pack(fill="x", **padding)
        tk.Label(cadre_format, text="Format :").pack(side="left")
        self.format_var = tk.StringVar(value="video")
        tk.Radiobutton(cadre_format, text="Vidéo (max 1080p)", variable=self.format_var, value="video").pack(side="left", padx=10)
        tk.Radiobutton(cadre_format, text="Audio seul (MP3)", variable=self.format_var, value="audio").pack(side="left")

        self.label_ffmpeg = tk.Label(self.root, text="Vérification des outils...", fg="gray", font=("Segoe UI", 8))
        self.label_ffmpeg.pack(pady=(0, 5))

        self.bouton_telecharger = tk.Button(
            self.root, text="Télécharger", font=("Segoe UI", 11, "bold"),
            bg="#e02f2f", fg="white", command=self.lancer_telechargement,
            state="disabled"
        )
        self.bouton_telecharger.pack(pady=15, ipadx=20, ipady=5)

        self.progress = ttk.Progressbar(self.root, orient="horizontal", length=520, mode="determinate")
        self.progress.pack(pady=5)

        self.label_statut = tk.Label(self.root, text="Initialisation...", fg="gray")
        self.label_statut.pack(pady=5)

    def choisir_dossier(self):
        dossier = filedialog.askdirectory()
        if dossier:
            self.dossier_sortie = dossier
            self.label_dossier.config(text=dossier)

    # ------------------------------------------------------------------
    # Installation automatique de ffmpeg (une seule fois, invisible ensuite)
    # ------------------------------------------------------------------
    def demarrer_verification_ffmpeg(self):
        threading.Thread(target=self.verifier_ou_installer_ffmpeg, daemon=True).start()

    def chemin_ffmpeg_local(self):
        if not os.path.isdir(DOSSIER_FFMPEG):
            return None
        for racine, _dirs, fichiers in os.walk(DOSSIER_FFMPEG):
            for f in fichiers:
                if f.lower() == "ffmpeg.exe":
                    return racine
        return None

    def verifier_ou_installer_ffmpeg(self):
        chemin_systeme = shutil.which("ffmpeg")
        if chemin_systeme:
            self.chemin_ffmpeg = os.path.dirname(chemin_systeme)
            self.root.after(0, self.ffmpeg_pret, "Prêt ✅")
            return

        dossier_local = self.chemin_ffmpeg_local()
        if dossier_local:
            self.chemin_ffmpeg = dossier_local
            self.root.after(0, self.ffmpeg_pret, "Prêt ✅")
            return

        if os.name != "nt":
            self.root.after(
                0, self.ffmpeg_indisponible,
                "ffmpeg introuvable (installe-le via ton gestionnaire de paquets pour la pleine qualité)."
            )
            return

        try:
            self.root.after(0, lambda: self.label_ffmpeg.config(
                text="Configuration initiale (une seule fois)...", fg="black"))

            os.makedirs(DOSSIER_FFMPEG, exist_ok=True)
            chemin_zip = os.path.join(DOSSIER_FFMPEG, "ffmpeg.zip")

            def hook_dl(bloc_num, taille_bloc, taille_totale):
                if taille_totale > 0:
                    pourcentage = min(100, bloc_num * taille_bloc / taille_totale * 100)
                    self.root.after(0, lambda: self.label_ffmpeg.config(
                        text=f"Configuration initiale... {pourcentage:.0f}%"))

            urllib.request.urlretrieve(URL_FFMPEG_WINDOWS, chemin_zip, hook_dl)

            self.root.after(0, lambda: self.label_ffmpeg.config(text="Configuration initiale... finalisation"))
            with zipfile.ZipFile(chemin_zip, "r") as archive:
                archive.extractall(DOSSIER_FFMPEG)
            os.remove(chemin_zip)

            dossier_local = self.chemin_ffmpeg_local()
            if not dossier_local:
                raise RuntimeError("composant introuvable après extraction.")

            self.chemin_ffmpeg = dossier_local
            self.root.after(0, self.ffmpeg_pret, "Prêt ✅ (configuration initiale terminée)")

        except Exception as erreur:
            self.root.after(
                0, self.ffmpeg_indisponible,
                f"Configuration initiale impossible : {erreur}"
            )

    def ffmpeg_pret(self, message):
        self.label_ffmpeg.config(text=message, fg="green")
        self.bouton_telecharger.config(state="normal")
        self.label_statut.config(text="Prêt. Colle un lien et clique sur Télécharger.", fg="gray")

    def ffmpeg_indisponible(self, message):
        self.label_ffmpeg.config(text=message + " — mode simplifié.", fg="#b8860b")
        self.bouton_telecharger.config(state="normal")
        self.label_statut.config(text="Prêt (qualité possiblement limitée).", fg="gray")

    # ------------------------------------------------------------------
    # Téléchargement
    # ------------------------------------------------------------------
    def lancer_telechargement(self):
        url = self.entree_url.get().strip()
        if not url:
            messagebox.showwarning("Lien manquant", "Merci de coller un lien YouTube.")
            return

        self.bouton_telecharger.config(state="disabled", text="Téléchargement...")
        self.progress["value"] = 0
        self.label_statut.config(text="Préparation...", fg="black")

        threading.Thread(target=self.telecharger, args=(url,), daemon=True).start()

    def hook_progression(self, d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            if total:
                pourcentage = d["downloaded_bytes"] / total * 100
                self.progress["value"] = pourcentage
                self.label_statut.config(text=f"Téléchargement... {pourcentage:.1f}%")
        elif d["status"] == "finished":
            self.label_statut.config(text="Fusion / conversion...")

    def telecharger(self, url):
        try:
            self.deux_fichiers = False
            options_communes = {
                "outtmpl": os.path.join(self.dossier_sortie, "%(title)s.%(ext)s"),
                "progress_hooks": [self.hook_progression],
            }
            if self.chemin_ffmpeg:
                options_communes["ffmpeg_location"] = self.chemin_ffmpeg

            if self.format_var.get() == "audio":
                if self.chemin_ffmpeg:
                    options = {
                        **options_communes,
                        "format": "bestaudio/best",
                        "postprocessors": [{
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3",
                            "preferredquality": "192",
                        }],
                    }
                else:
                    options = {**options_communes, "format": "bestaudio/best"}
                with yt_dlp.YoutubeDL(options) as ydl:
                    info = ydl.extract_info(url, download=True)
                    self.resolution_obtenue = "?"

            else:
                if self.chemin_ffmpeg:
                    options = {
                        **options_communes,
                        "format": (
                            "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]"
                            "/bestvideo[height<=1080]+bestaudio"
                            "/best[height<=1080]/best"
                        ),
                        "merge_output_format": "mp4",
                    }
                    with yt_dlp.YoutubeDL(options) as ydl:
                        info = ydl.extract_info(url, download=True)
                        self.resolution_obtenue = info.get("height", "?")
                else:
                    # Sans ffmpeg : on tente un flux déjà fusionné, sinon
                    # on télécharge vidéo + audio séparément (2 fichiers).
                    options = {**options_communes, "format": "best[acodec!=none][vcodec!=none]/best"}
                    try:
                        with yt_dlp.YoutubeDL(options) as ydl:
                            info = ydl.extract_info(url, download=True)
                            self.resolution_obtenue = info.get("height", "?")
                    except yt_dlp.utils.DownloadError:
                        self.deux_fichiers = True
                        options_video = {
                            "outtmpl": os.path.join(self.dossier_sortie, "%(title)s_video_sans_son.%(ext)s"),
                            "progress_hooks": [self.hook_progression],
                            "format": "bestvideo/best",
                        }
                        with yt_dlp.YoutubeDL(options_video) as ydl:
                            info = ydl.extract_info(url, download=True)
                            self.resolution_obtenue = info.get("height", "?")

                        options_audio = {
                            "outtmpl": os.path.join(self.dossier_sortie, "%(title)s_audio.%(ext)s"),
                            "progress_hooks": [self.hook_progression],
                            "format": "bestaudio/best",
                        }
                        with yt_dlp.YoutubeDL(options_audio) as ydl:
                            ydl.extract_info(url, download=True)

            self.root.after(0, self.telechargement_termine, True, None)

        except Exception as erreur:
            self.root.after(0, self.telechargement_termine, False, str(erreur))

    def telechargement_termine(self, succes, erreur):
        self.bouton_telecharger.config(state="normal", text="Télécharger")
        if succes:
            self.progress["value"] = 100
            resolution = getattr(self, "resolution_obtenue", "?")
            texte_resolution = f" ({resolution}p)" if isinstance(resolution, int) else ""

            if getattr(self, "deux_fichiers", False):
                self.label_statut.config(text=f"Terminé (2 fichiers séparés){texte_resolution} ✅", fg="green")
                messagebox.showinfo(
                    "Terminé",
                    "Cette vidéo n'a pas de flux vidéo+audio combiné chez YouTube.\n\n"
                    f"2 fichiers ont été créés{texte_resolution} dans :\n{self.dossier_sortie}"
                )
            else:
                self.label_statut.config(text=f"Téléchargement terminé ✅{texte_resolution}", fg="green")
                messagebox.showinfo("Terminé", f"Fichier téléchargé{texte_resolution} dans :\n{self.dossier_sortie}")
        else:
            self.label_statut.config(text="Erreur lors du téléchargement ❌", fg="red")
            messagebox.showerror("Erreur", f"Une erreur est survenue :\n{erreur}")


if __name__ == "__main__":
    fenetre = tk.Tk()
    app = YoutubeDownloaderApp(fenetre)
    fenetre.mainloop()