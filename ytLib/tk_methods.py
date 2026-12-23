import io
import platform
import queue
import threading
import webbrowser
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog
from urllib.request import urlopen

import customtkinter as ctk
from moviepy import AudioFileClip
from PIL import Image
from pytubefix import YouTube


class TkClass:
    file_ico = "descargaryt.ico"
    title_app = "Descargar videos de YouTube"
    repository_url = "https://github.com/dmtzs/DownYoutube"
    quality_options = ("Alta calidad", "Baja calidad", "Solo audio (MP3)")

    def __init__(self) -> None:
        self.root: ctk.CTk | None = None
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.busy = False
        self.video_info: dict[str, object] | None = None
        self.preview_url = ""
        self.thumbnail_image: ctk.CTkImage | None = None

    def GUI(self) -> None:
        ctk.set_appearance_mode("system")
        ctk.set_default_color_theme("blue")

        self.root = ctk.CTk()
        self.root.title(self.title_app)
        self.root.geometry("860x780")
        self.root.minsize(680, 650)

        if platform.system() == "Windows":
            icon_path = Path(__file__).resolve().parents[1] / self.file_ico
            if icon_path.is_file():
                self.root.iconbitmap(str(icon_path))

        self._build_interface()
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self.root.after(100, self._process_events)
        self.root.mainloop()

    def _build_interface(self) -> None:
        assert self.root is not None
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        page = ctk.CTkScrollableFrame(self.root, fg_color="transparent")
        page.grid(row=0, column=0, sticky="nsew", padx=24, pady=20)
        page.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            page,
            text="YouTube Downloader",
            font=ctk.CTkFont(size=28, weight="bold"),
        ).grid(row=0, column=0, sticky="w", pady=(4, 2))
        ctk.CTkLabel(
            page,
            text="Descarga videos o extrae audio de enlaces públicos.",
            text_color=("gray35", "gray70"),
        ).grid(row=1, column=0, sticky="w", pady=(0, 20))

        url_card = ctk.CTkFrame(page)
        url_card.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        url_card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            url_card, text="Enlace del video", font=ctk.CTkFont(weight="bold")
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 8))

        self.url_var = ctk.StringVar()
        self.url_entry = ctk.CTkEntry(
            url_card,
            textvariable=self.url_var,
            placeholder_text="https://www.youtube.com/watch?v=...",
            height=40,
        )
        self.url_entry.grid(row=1, column=0, sticky="ew", padx=(16, 8), pady=(0, 14))
        self.url_entry.bind("<Return>", lambda _event: self._preview_video())
        self.url_var.trace_add("write", self._on_url_changed)

        self.preview_button = ctk.CTkButton(
            url_card, text="Obtener información", command=self._preview_video, height=40
        )
        self.preview_button.grid(row=1, column=1, padx=(0, 16), pady=(0, 14))

        self.info_card = ctk.CTkFrame(page)
        self.info_card.grid(row=3, column=0, sticky="ew", pady=(0, 14))
        self.info_card.grid_columnconfigure(1, weight=1)
        self.thumbnail_label = ctk.CTkLabel(
            self.info_card, text="La vista previa aparecerá aquí", width=260, height=146
        )
        self.thumbnail_label.grid(row=0, column=0, rowspan=3, padx=16, pady=16)
        self.title_label = ctk.CTkLabel(
            self.info_card,
            text="",
            font=ctk.CTkFont(size=16, weight="bold"),
            wraplength=480,
            justify="left",
            anchor="w",
        )
        self.title_label.grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=(18, 4))
        self.author_label = ctk.CTkLabel(
            self.info_card, text="", text_color=("gray35", "gray70"), anchor="w"
        )
        self.author_label.grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=4)
        self.description_box = ctk.CTkTextbox(self.info_card, height=105, wrap="word")
        self.description_box.grid(
            row=2, column=1, sticky="ew", padx=(0, 16), pady=(4, 16)
        )
        self.description_box.configure(state="disabled")

        output_card = ctk.CTkFrame(page)
        output_card.grid(row=4, column=0, sticky="ew", pady=(0, 14))
        output_card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            output_card, text="Destino y formato", font=ctk.CTkFont(weight="bold")
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 8))

        self.folder_var = ctk.StringVar()
        self.folder_entry = ctk.CTkEntry(
            output_card, textvariable=self.folder_var, state="disabled", height=38
        )
        self.folder_entry.grid(
            row=1, column=0, sticky="ew", padx=(16, 8), pady=(0, 14)
        )
        self.folder_button = ctk.CTkButton(
            output_card, text="Elegir carpeta", command=self._choose_folder, height=38
        )
        self.folder_button.grid(row=1, column=1, padx=(0, 16), pady=(0, 14))

        self.quality_var = ctk.StringVar(value=self.quality_options[0])
        self.quality_menu = ctk.CTkOptionMenu(
            output_card,
            values=list(self.quality_options),
            variable=self.quality_var,
            height=38,
            dynamic_resizing=False,
        )
        self.quality_menu.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 14))

        action_row = ctk.CTkFrame(page, fg_color="transparent")
        action_row.grid(row=5, column=0, sticky="ew", pady=(2, 8))
        action_row.grid_columnconfigure(0, weight=1)
        self.download_button = ctk.CTkButton(
            action_row,
            text="Descargar",
            command=self._download_video,
            height=44,
            font=ctk.CTkFont(size=15, weight="bold"),
            state="disabled",
        )
        self.download_button.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.repository_button = ctk.CTkButton(
            action_row,
            text="Repositorio",
            command=lambda: webbrowser.open(self.repository_url),
            height=44,
            width=130,
            fg_color=("gray70", "gray30"),
            hover_color=("gray60", "gray40"),
        )
        self.repository_button.grid(row=0, column=1)

        self.progress = ctk.CTkProgressBar(page, mode="determinate")
        self.progress.grid(row=6, column=0, sticky="ew", pady=(6, 4))
        self.progress.set(0)
        self.status_label = ctk.CTkLabel(
            page, text="Pega un enlace y obtén su información.", anchor="w", wraplength=760
        )
        self.status_label.grid(row=7, column=0, sticky="ew", pady=(2, 8))

    def _on_url_changed(self, *_args: object) -> None:
        self.video_info = None
        self.preview_url = ""
        self._clear_video_info()
        self._set_status("Obtén la información del video antes de descargar.")
        self._update_download_state()

    def _preview_video(self) -> None:
        url = self.url_var.get().strip()
        if not url:
            self._set_status("Ingresa el enlace del video.", error=True)
            return

        self._start_task("preview", lambda: self._load_video_info(url))

    @staticmethod
    def _load_video_info(url: str) -> dict[str, object]:
        video = YouTube(url)
        thumbnail: Image.Image | None = None
        thumbnail_error = ""
        if video.thumbnail_url:
            try:
                with urlopen(video.thumbnail_url, timeout=15) as response:
                    thumbnail_data = response.read()
                with Image.open(io.BytesIO(thumbnail_data)) as image:
                    thumbnail = image.convert("RGB")
            except OSError as error:
                thumbnail_error = f"No se pudo cargar la miniatura: {error}"

        return {
            "url": url,
            "title": video.title,
            "author": video.author,
            "description": video.description,
            "thumbnail": thumbnail,
            "thumbnail_error": thumbnail_error,
        }

    def _choose_folder(self) -> None:
        initial_dir = self.folder_var.get()
        if not initial_dir or not Path(initial_dir).is_dir():
            initial_dir = str(Path.home())
        folder = filedialog.askdirectory(
            title="Selecciona dónde guardar el archivo",
            initialdir=initial_dir,
            mustexist=True,
            parent=self.root,
        )
        if folder:
            self.folder_var.set(folder)
            self._update_download_state()

    def _download_video(self) -> None:
        url = self.url_var.get().strip()
        folder = self.folder_var.get().strip()
        if not self.video_info or self.preview_url != url:
            self._set_status("Obtén primero la información del enlace actual.", error=True)
            return
        if not folder or not Path(folder).is_dir():
            self._set_status("Elige una carpeta de destino válida.", error=True)
            return

        quality = self.quality_var.get()
        self._start_task(
            "download",
            lambda: self._download_to_folder(url, folder, quality),
        )

    def _download_to_folder(self, url: str, folder: str, quality: str) -> str:
        video = YouTube(url, on_progress_callback=self._on_progress)
        if quality == self.quality_options[0]:
            stream = video.streams.get_highest_resolution()
        elif quality == self.quality_options[1]:
            stream = video.streams.get_lowest_resolution()
        else:
            stream = video.streams.get_audio_only()

        if stream is None:
            raise RuntimeError("No se encontró un formato disponible para este video.")

        downloaded = stream.download(output_path=folder)
        if not downloaded:
            raise RuntimeError("La biblioteca no devolvió la ruta del archivo descargado.")

        output_path = Path(downloaded)
        if quality == self.quality_options[2]:
            mp3_path = output_path.with_suffix(".mp3")
            audio = AudioFileClip(str(output_path))
            try:
                audio.write_audiofile(str(mp3_path))
            finally:
                audio.close()
            output_path.unlink()
            output_path = mp3_path

        return str(output_path)

    def _on_progress(self, stream: object, _chunk: bytes, bytes_remaining: int) -> None:
        total_size = getattr(stream, "filesize", None) or getattr(
            stream, "filesize_approx", None
        )
        if total_size:
            progress = max(0.0, min(1.0, 1 - bytes_remaining / total_size))
            self.events.put(("progress", progress))

    def _start_task(self, action: str, work: Callable[[], object]) -> None:
        if self.busy:
            return
        self.busy = True
        self._update_download_state()
        self.preview_button.configure(state="disabled")
        self.url_entry.configure(state="disabled")
        self.progress.set(0)
        self._set_status("Consultando el servicio..." if action == "preview" else "Descargando...")

        def run() -> None:
            try:
                result = work()
            except Exception as error:
                self.events.put(("error", f"{type(error).__name__}: {error}"))
            else:
                self.events.put((action, result))
            finally:
                self.events.put(("finished", None))

        threading.Thread(target=run, daemon=True).start()

    def _process_events(self) -> None:
        if self.root is None:
            return
        try:
            while True:
                action, payload = self.events.get_nowait()
                if action == "preview":
                    info = payload
                    if isinstance(info, dict):
                        self._show_video_info(info)
                elif action == "download":
                    self.progress.set(1)
                    self._set_status(f"Descarga completada: {payload}")
                elif action == "progress" and isinstance(payload, (int, float)):
                    self.progress.set(float(payload))
                elif action == "error":
                    self.progress.set(0)
                    self._set_status(str(payload), error=True)
                elif action == "finished":
                    self.busy = False
                    self.preview_button.configure(state="normal")
                    self.url_entry.configure(state="normal")
                    self._update_download_state()
        except queue.Empty:
            pass
        self.root.after(100, self._process_events)

    def _show_video_info(self, info: dict[str, object]) -> None:
        self.video_info = info
        self.preview_url = str(info["url"])
        self.title_label.configure(text=str(info["title"]))
        self.author_label.configure(text=f"Canal: {info['author']}")

        description = str(info["description"] or "")
        self.description_box.configure(state="normal")
        self.description_box.delete("1.0", "end")
        self.description_box.insert("1.0", description[:5000] or "Sin descripción.")
        self.description_box.configure(state="disabled")

        thumbnail = info["thumbnail"]
        if isinstance(thumbnail, Image.Image):
            thumbnail.thumbnail((320, 180), Image.Resampling.LANCZOS)
            self.thumbnail_image = ctk.CTkImage(
                light_image=thumbnail, dark_image=thumbnail, size=(320, 180)
            )
            self.thumbnail_label.configure(image=self.thumbnail_image, text="")
        else:
            self.thumbnail_label.configure(image=None, text="Vista previa no disponible")

        thumbnail_error = str(info.get("thumbnail_error") or "")
        status = "Información lista. Selecciona destino y formato."
        if thumbnail_error:
            status = f"Información lista. {thumbnail_error}"
        self._set_status(status, error=bool(thumbnail_error))
        self._update_download_state()

    def _clear_video_info(self) -> None:
        self.title_label.configure(text="")
        self.author_label.configure(text="")
        self.description_box.configure(state="normal")
        self.description_box.delete("1.0", "end")
        self.description_box.configure(state="disabled")
        self.thumbnail_label.configure(image=None, text="La vista previa aparecerá aquí")
        self.thumbnail_image = None

    def _update_download_state(self) -> None:
        if not hasattr(self, "download_button"):
            return
        ready = (
            not self.busy
            and self.video_info is not None
            and self.preview_url == self.url_var.get().strip()
            and bool(self.folder_var.get().strip())
        )
        self.download_button.configure(state="normal" if ready else "disabled")

    def _set_status(self, text: str, error: bool = False) -> None:
        self.status_label.configure(
            text=text,
            text_color=("red", "#ff6b6b") if error else ("gray15", "gray85"),
        )

    def _close(self) -> None:
        if self.root is not None:
            self.root.destroy()
            self.root = None
