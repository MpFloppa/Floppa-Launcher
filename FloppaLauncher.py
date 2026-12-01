import os
import sys
import json
import shutil
import subprocess
import threading
import urllib.request
import urllib.parse
import uuid
import traceback
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw
import customtkinter as ctk
import minecraft_launcher_lib


def get_resource_path(relative_path: str) -> str:
    """Возвращает правильный путь к ресурсам как при запуске .py, так и внутри .exe (PyInstaller)."""
    if hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


BG_IMAGE_PATH = get_resource_path("backround.jpg")
ICON_IMAGE_PATH = get_resource_path("icon.ico")

BG_DARK = "#0b0812"
PANEL_BG = "#120d1d"
CARD_BG = "#181228"
CARD_INNER = "#221936"
PURPLE_MAIN = "#8b5cf6"
PURPLE_HOVER = "#7c3aed"
PURPLE_LIGHT = "#c4b5fd"
TEXT_MUTED = "#9ca3af"

ctk.set_appearance_mode("dark")


class FloppaLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("FloppaLauncher — Black & Purple Edition")
        self.geometry("920x580")
        self.resizable(False, False)
        self.configure(fg_color=BG_DARK)

        # Установка иконки окна напрямую из icon.ico
        if os.path.exists(ICON_IMAGE_PATH):
            try:
                self.iconbitmap(ICON_IMAGE_PATH)
            except Exception as e:
                print("Не удалось установить иконку окна:", e)

        self.minecraft_dir = "C:\\FloppaLauncher_Data"
        self.assets_store = os.path.join(self.minecraft_dir, "launcher_assets")
        self.mods_dir = os.path.join(self.minecraft_dir, "mods")
        os.makedirs(self.assets_store, exist_ok=True)
        os.makedirs(self.mods_dir, exist_ok=True)

        self.config_path = os.path.join(self.assets_store, "config.json")
        self.skin_path = os.path.join(self.assets_store, "skin.png")
        self.cape_path = os.path.join(self.assets_store, "cape.png")

        self.config_data = self.load_config()

        # --- ФОН ИЗ ФАЙЛА backround.jpg ---
        self.bg_label = ctk.CTkLabel(self, text="")
        self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        self.setup_fixed_background()

        # --- ПЛАВАЮЩАЯ ЛЕВАЯ ПАНЕЛЬ ---
        self.sidebar = ctk.CTkFrame(
            self, width=210, height=540, corner_radius=18,
            fg_color=PANEL_BG, border_width=2, border_color=PURPLE_MAIN
        )
        self.sidebar.place(x=18, y=20)
        self.sidebar.pack_propagate(False)

        # Загрузка логотипа из icon.ico
        if os.path.exists(ICON_IMAGE_PATH):
            try:
                logo_pil = Image.open(ICON_IMAGE_PATH).convert("RGBA")
                self.logo_ctk = ctk.CTkImage(light_image=logo_pil, dark_image=logo_pil, size=(72, 72))
                ctk.CTkLabel(self.sidebar, image=self.logo_ctk, text="", fg_color="transparent").pack(pady=(20, 6))
            except Exception:
                ctk.CTkLabel(self.sidebar, text="🐱", font=ctk.CTkFont(size=48)).pack(pady=(20, 6))
        else:
            ctk.CTkLabel(self.sidebar, text="🐱", font=ctk.CTkFont(size=48)).pack(pady=(20, 6))

        self.logo_label = ctk.CTkLabel(
            self.sidebar, text="FLOPPA\nLAUNCHER",
            font=ctk.CTkFont(size=22, weight="bold"), text_color=PURPLE_MAIN
        )
        self.logo_label.pack(pady=(0, 4))

        self.sub_logo = ctk.CTkLabel(
            self.sidebar, text="Alpha version",
            font=ctk.CTkFont(size=10, weight="bold"), text_color=PURPLE_LIGHT
        )
        self.sub_logo.pack(pady=(0, 18))

        self.btn_play_tab = self.create_nav_button("🎮  Главная", self.show_play_tab)
        self.btn_mods_tab = self.create_nav_button("📦  Моды", self.show_mods_tab)
        self.btn_skin_tab = self.create_nav_button("👕  Скин и Плащ", self.show_skin_tab)
        self.btn_tweak_tab = self.create_nav_button("⚡  Utility Меню", self.show_tweak_tab)

        self.version_badge = ctk.CTkLabel(
            self.sidebar, text="FloppaLauncher v3.9",
            font=ctk.CTkFont(size=11), text_color=TEXT_MUTED
        )
        self.version_badge.pack(side="bottom", pady=14)

        # --- ПЛАВАЮЩАЯ ПРАВАЯ КАРТОЧКА ---
        self.main_area = ctk.CTkFrame(
            self, width=648, height=500, corner_radius=18,
            fg_color=CARD_BG, border_width=2, border_color="#4c2889"
        )
        self.main_area.place(x=250, y=40)
        self.main_area.pack_propagate(False)

        self.frame_play = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.frame_mods = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.frame_skin = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.frame_tweak = ctk.CTkFrame(self.main_area, fg_color="transparent")

        self.setup_play_tab()
        self.setup_mods_tab()
        self.setup_skin_tab()
        self.setup_tweak_tab()

        self.show_play_tab()
        threading.Thread(target=self.load_versions, daemon=True).start()

    def load_config(self):
        default_cfg = {
            "username": "BigFloppa",
            "version": "",
            "ram": 4,
            "fullbright": True,
            "no_hurtcam": True,
            "fps_boost": False,
            "raw_input": True
        }
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    default_cfg.update(json.load(f))
            except Exception:
                pass
        return default_cfg

    def save_config(self):
        self.config_data["username"] = self.username_entry.get().strip() or "BigFloppa"
        self.config_data["version"] = self.version_var.get()
        self.config_data["loader"] = "Fabric"
        self.config_data["ram"] = int(self.ram_slider.get())
        self.config_data["fullbright"] = self.var_fullbright.get()
        self.config_data["no_hurtcam"] = self.var_no_hurtcam.get()
        self.config_data["fps_boost"] = self.var_fps_boost.get()
        self.config_data["raw_input"] = self.var_raw_input.get()

        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.config_data, f, ensure_ascii=False, indent=2)

    def setup_fixed_background(self):
        if os.path.exists(BG_IMAGE_PATH):
            try:
                raw_bg = Image.open(BG_IMAGE_PATH).convert("RGBA").resize((920, 580), Image.Resampling.LANCZOS)
                purple_tint = Image.new("RGBA", (920, 580), (20, 10, 42, 55))
                blended = Image.alpha_composite(raw_bg, purple_tint).convert("RGB")
                self.bg_ctk_img = ctk.CTkImage(light_image=blended, dark_image=blended, size=(920, 580))
                self.bg_label.configure(image=self.bg_ctk_img)
                return
            except Exception as e:
                print("Ошибка загрузки backround.jpg:", e)
        self.bg_label.configure(fg_color=BG_DARK)

    def create_nav_button(self, text, command):
        btn = ctk.CTkButton(
            self.sidebar, text=text, command=command,
            height=42, corner_radius=10, anchor="w",
            fg_color="transparent", hover_color="#231938",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        btn.pack(fill="x", padx=14, pady=5)
        return btn

    def switch_tab(self, active_frame, active_btn):
        for frame in (self.frame_play, self.frame_mods, self.frame_skin, self.frame_tweak):
            frame.pack_forget()
        for btn in (self.btn_play_tab, self.btn_mods_tab, self.btn_skin_tab, self.btn_tweak_tab):
            btn.configure(fg_color="transparent", text_color="white")

        active_frame.pack(fill="both", expand=True, padx=22, pady=18)
        active_btn.configure(fg_color=PURPLE_MAIN, text_color="#ffffff")

    def show_play_tab(self):
        self.switch_tab(self.frame_play, self.btn_play_tab)

    def show_mods_tab(self):
        self.switch_tab(self.frame_mods, self.btn_mods_tab)
        self.refresh_installed_mods()

    def show_skin_tab(self):
        self.switch_tab(self.frame_skin, self.btn_skin_tab)

    def show_tweak_tab(self):
        self.switch_tab(self.frame_tweak, self.btn_tweak_tab)

    def open_mods_folder(self):
        os.makedirs(self.mods_dir, exist_ok=True)
        try:
            os.startfile(self.mods_dir)
        except AttributeError:
            subprocess.Popen(["xdg-open", self.mods_dir])

    def setup_play_tab(self):
        ctk.CTkLabel(self.frame_play, text="FloppaLauncher", font=ctk.CTkFont(size=23, weight="bold"), text_color="white").pack(anchor="w")
        ctk.CTkLabel(self.frame_play, text="Профиль Fabric, персональный скин по нику и быстрый доступ к модам", text_color=PURPLE_LIGHT).pack(anchor="w", pady=(0, 12))

        card = ctk.CTkFrame(self.frame_play, fg_color=CARD_INNER, corner_radius=12, border_width=1, border_color="#382859")
        card.pack(fill="x", pady=4, ipady=6)

        ctk.CTkLabel(card, text="Никнейм игрока:", font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", padx=18, pady=(10, 3))
        self.username_entry = ctk.CTkEntry(
            card, placeholder_text="Введите ник...", width=350, height=36,
            fg_color=BG_DARK, border_color=PURPLE_MAIN
        )
        self.username_entry.insert(0, self.config_data.get("username", "BigFloppa"))
        self.username_entry.pack(anchor="w", padx=18, pady=(0, 8))

        row_ver = ctk.CTkFrame(card, fg_color="transparent")
        row_ver.pack(fill="x", padx=18, pady=(2, 8))

        col_v = ctk.CTkFrame(row_ver, fg_color="transparent")
        col_v.pack(side="left", padx=(0, 18))
        ctk.CTkLabel(col_v, text="Версия Minecraft :", font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", pady=(0, 3))
        self.version_var = ctk.StringVar(value=self.config_data.get("version") or "Загрузка...")
        self.version_menu = ctk.CTkOptionMenu(
            col_v, variable=self.version_var, values=["Загрузка..."], width=200, height=36,
            fg_color=PURPLE_MAIN, button_color=PURPLE_HOVER, button_hover_color="#5b21b6"
        )
        self.version_menu.pack(anchor="w")

        col_m = ctk.CTkFrame(row_ver, fg_color="transparent")
        col_m.pack(side="left")
        ctk.CTkLabel(col_m, text="Управление модами:", font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", pady=(0, 3))
        self.btn_open_mods = ctk.CTkButton(
            col_m, text="📁 Папка с модами", width=185, height=36,
            fg_color="#2d2247", hover_color="#4c1d95", border_width=1, border_color=PURPLE_MAIN,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.open_mods_folder
        )
        self.btn_open_mods.pack(anchor="w")

        saved_ram = self.config_data.get("ram", 4)
        self.ram_label = ctk.CTkLabel(card, text=f"Выделено оперативной памяти: {saved_ram} ГБ", font=ctk.CTkFont(size=13, weight="bold"))
        self.ram_label.pack(anchor="w", padx=18, pady=(2, 2))
        self.ram_slider = ctk.CTkSlider(
            card, from_=1, to=16, number_of_steps=15, width=360,
            button_color=PURPLE_MAIN, button_hover_color=PURPLE_HOVER, progress_color=PURPLE_MAIN,
            command=lambda v: self.ram_label.configure(text=f"Выделено оперативной памяти: {int(v)} ГБ")
        )
        self.ram_slider.set(saved_ram)
        self.ram_slider.pack(anchor="w", padx=18, pady=(2, 10))

        self.status_label = ctk.CTkLabel(self.frame_play, text="Готов к запуску Fabric", text_color=PURPLE_LIGHT, font=ctk.CTkFont(size=13))
        self.status_label.pack(pady=(10, 4))

        self.progress_bar = ctk.CTkProgressBar(self.frame_play, width=540, height=10, progress_color=PURPLE_MAIN, fg_color=BG_DARK)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=(0, 12))

        self.play_button = ctk.CTkButton(
            self.frame_play, text="▶  ЗАПУСТИТЬ ",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=48, corner_radius=12,
            fg_color=PURPLE_MAIN, hover_color=PURPLE_HOVER,
            command=self.start_launch_thread
        )
        self.play_button.pack(fill="x")

    # --- ВКЛАДКА МОДОВ (MODRINTH + АВТОУСТАНОВКА ВСЕХ ДОП. МОДОВ / ЗАВИСИМОСТЕЙ) ---
    def setup_mods_tab(self):
        header_row = ctk.CTkFrame(self.frame_mods, fg_color="transparent")
        header_row.pack(fill="x")

        title_col = ctk.CTkFrame(header_row, fg_color="transparent")
        title_col.pack(side="left")
        ctk.CTkLabel(title_col, text="Менеджер модов (Modrinth)", font=ctk.CTkFont(size=22, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(title_col, text="Поиск и автозагрузка модов Fabric + всех нужных зависимостей", text_color=PURPLE_LIGHT).pack(anchor="w")

        ctk.CTkButton(
            header_row, text="📁 Папка mods", width=130, height=34,
            fg_color="#2d2247", hover_color="#4c1d95", border_width=1, border_color=PURPLE_MAIN,
            font=ctk.CTkFont(size=12, weight="bold"), command=self.open_mods_folder
        ).pack(side="right", pady=4)

        search_row = ctk.CTkFrame(self.frame_mods, fg_color="transparent")
        search_row.pack(fill="x", pady=(10, 6))

        self.mod_search_entry = ctk.CTkEntry(
            search_row, placeholder_text="Поиск (например: Sodium, Iris, Appleskin, JEI)...",
            height=36, fg_color=BG_DARK, border_color=PURPLE_MAIN
        )
        self.mod_search_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.mod_search_entry.bind("<Return>", lambda e: self.start_mod_search())

        self.btn_mod_search = ctk.CTkButton(
            search_row, text="🔍 Найти", width=105, height=36,
            fg_color=PURPLE_MAIN, hover_color=PURPLE_HOVER,
            font=ctk.CTkFont(size=13, weight="bold"), command=self.start_mod_search
        )
        self.btn_mod_search.pack(side="right")

        self.mods_status_label = ctk.CTkLabel(
            self.frame_mods, text="Введите название мода или нажмите «Найти» (все доп. библиотеки скачаются сами)",
            text_color=PURPLE_LIGHT, font=ctk.CTkFont(size=11)
        )
        self.mods_status_label.pack(anchor="w", pady=(0, 4))

        self.mods_results_scroll = ctk.CTkScrollableFrame(
            self.frame_mods, height=185, fg_color=CARD_INNER, corner_radius=12,
            border_width=1, border_color="#382859"
        )
        self.mods_results_scroll.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            self.frame_mods, text="Установленные моды в папке:",
            font=ctk.CTkFont(size=13, weight="bold"), text_color="white"
        ).pack(anchor="w", pady=(2, 4))

        self.installed_mods_scroll = ctk.CTkScrollableFrame(
            self.frame_mods, height=105, fg_color=CARD_INNER, corner_radius=12,
            border_width=1, border_color="#382859"
        )
        self.installed_mods_scroll.pack(fill="both", expand=True)

    def start_mod_search(self):
        mc_version = self.version_var.get()
        if mc_version in ("Загрузка...", "Нет сети", ""):
            self.mods_status_label.configure(text="Сначала дождитесь загрузки версии Minecraft на Главной!", text_color="#f87171")
            return

        query = self.mod_search_entry.get().strip()
        self.btn_mod_search.configure(state="disabled")
        self.mods_status_label.configure(text=f"Поиск модов Fabric для {mc_version}...", text_color=PURPLE_LIGHT)

        for widget in self.mods_results_scroll.winfo_children():
            widget.destroy()

        threading.Thread(target=self._search_mods_worker, args=(query, mc_version), daemon=True).start()

    def _search_mods_worker(self, query: str, mc_version: str):
        try:
            # 1. Ищем с точным совпадением версии игры
            facets_exact = json.dumps([
                ["project_type:mod"],
                ["categories:fabric"],
                [f"versions:{mc_version}"]
            ])
            params = urllib.parse.urlencode({
                "query": query,
                "facets": facets_exact,
                "limit": 20
            })
            url = f"https://api.modrinth.com/v2/search?{params}"
            req = urllib.request.Request(url, headers={"User-Agent": "FloppaLauncher/3.9"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            hits = data.get("hits", [])
            fallback_used = False

            # 2. Если для новой/нестандартной версии (например 26.3) на Modrinth ещё нет тега версии,
            # ищем среди всех модов Fabric и подберём совместимый файл при установке
            if not hits:
                facets_any_ver = json.dumps([
                    ["project_type:mod"],
                    ["categories:fabric"]
                ])
                params_fallback = urllib.parse.urlencode({
                    "query": query,
                    "facets": facets_any_ver,
                    "limit": 20
                })
                url_fb = f"https://api.modrinth.com/v2/search?{params_fallback}"
                req_fb = urllib.request.Request(url_fb, headers={"User-Agent": "FloppaLauncher/3.9"})
                with urllib.request.urlopen(req_fb, timeout=15) as resp_fb:
                    data_fb = json.loads(resp_fb.read().decode("utf-8"))
                hits = data_fb.get("hits", [])
                fallback_used = True

            self.after(0, lambda: self._render_mod_results(hits, mc_version, fallback_used))
        except Exception as e:
            self.after(0, lambda: self.mods_status_label.configure(text=f"Ошибка поиска: {e}", text_color="#f87171"))
        finally:
            self.after(0, lambda: self.btn_mod_search.configure(state="normal"))

    def _render_mod_results(self, hits, mc_version: str, fallback_used: bool = False):
        for widget in self.mods_results_scroll.winfo_children():
            widget.destroy()

        if not hits:
            self.mods_status_label.configure(text=f"Ничего не найдено для Fabric {mc_version}.", text_color="#f87171")
            return

        if fallback_used:
            self.mods_status_label.configure(
                text=f"Для {mc_version} точных тегов нет — показаны моды Fabric ({len(hits)}) с автоподбором версии:",
                text_color="#fbbf24"
            )
        else:
            self.mods_status_label.configure(
                text=f"Найдено модов ({len(hits)}) для Fabric {mc_version}:",
                text_color=PURPLE_LIGHT
            )

        for mod in hits:
            project_id = mod.get("project_id")
            title = mod.get("title", "Без названия")
            desc = (mod.get("description") or "").replace("\n", " ")
            if len(desc) > 72:
                desc = desc[:69] + "..."
            downloads = mod.get("downloads", 0)

            card = ctk.CTkFrame(self.mods_results_scroll, fg_color=BG_DARK, corner_radius=8)
            card.pack(fill="x", pady=3, padx=4)

            info_col = ctk.CTkFrame(card, fg_color="transparent")
            info_col.pack(side="left", fill="both", expand=True, padx=10, pady=6)

            ctk.CTkLabel(
                info_col, text=f"{title}  •  ⬇ {downloads:,}".replace(",", " "),
                font=ctk.CTkFont(size=13, weight="bold"), text_color="white"
            ).pack(anchor="w")
            ctk.CTkLabel(
                info_col, text=desc,
                font=ctk.CTkFont(size=11), text_color=TEXT_MUTED
            ).pack(anchor="w")

            dl_btn = ctk.CTkButton(
                card, text="⬇ Установить", width=110, height=30,
                fg_color=PURPLE_MAIN, hover_color=PURPLE_HOVER,
                font=ctk.CTkFont(size=12, weight="bold")
            )
            dl_btn.configure(command=lambda pid=project_id, t=title, b=dl_btn: self.start_mod_download(pid, t, mc_version, b))
            dl_btn.pack(side="right", padx=10)

    def start_mod_download(self, project_id: str, title: str, mc_version: str, btn: ctk.CTkButton):
        btn.configure(state="disabled", text="Загрузка...")
        self.mods_status_label.configure(text=f"Скачивание «{title}» и доп. модов...", text_color=PURPLE_LIGHT)
        threading.Thread(target=self._download_mod_worker, args=(project_id, title, mc_version, btn), daemon=True).start()

    def _fetch_best_fabric_version(self, project_id: str, mc_version: str, version_id: str = None):
        if version_id:
            try:
                v_url = f"https://api.modrinth.com/v2/version/{version_id}"
                req = urllib.request.Request(v_url, headers={"User-Agent": "FloppaLauncher/3.9"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    candidate = json.loads(resp.read().decode("utf-8"))
                if "fabric" in candidate.get("loaders", []) and mc_version in candidate.get("game_versions", []):
                    return candidate
            except Exception:
                pass

        # 1. Пробуем точную версию игры + fabric
        api_exact = (
            f"https://api.modrinth.com/v2/project/{project_id}/version"
            f"?loaders=%5B%22fabric%22%5D&game_versions=%5B%22{mc_version}%22%5D"
        )
        req = urllib.request.Request(api_exact, headers={"User-Agent": "FloppaLauncher/3.9"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            versions_data = json.loads(resp.read().decode("utf-8"))
        if versions_data:
            return versions_data[0]

        # 2. Если точной версии нет (например, для новой 26.3), берём последнюю доступную версию для Fabric
        api_any = f"https://api.modrinth.com/v2/project/{project_id}/version?loaders=%5B%22fabric%22%5D"
        req_any = urllib.request.Request(api_any, headers={"User-Agent": "FloppaLauncher/3.9"})
        with urllib.request.urlopen(req_any, timeout=15) as resp_any:
            versions_any = json.loads(resp_any.read().decode("utf-8"))
        if versions_any:
            return versions_any[0]

        return None

    def _install_mod_with_dependencies(self, project_id: str, mc_version: str, visited: set, installed_names: list, version_id: str = None, is_root: bool = False):
        if not project_id or project_id in visited:
            return
        visited.add(project_id)

        version_obj = self._fetch_best_fabric_version(project_id, mc_version, version_id)
        if version_obj is None:
            if is_root:
                raise RuntimeError("У этого мода нет версий под Fabric")
            return

        files = version_obj.get("files", [])
        if not files:
            if is_root:
                raise RuntimeError("Файл мода не найден")
            return

        primary_file = next((f for f in files if f.get("primary")), files[0])
        jar_url = primary_file["url"]
        jar_name = primary_file["filename"]

        os.makedirs(self.mods_dir, exist_ok=True)
        dest_jar = os.path.join(self.mods_dir, jar_name)

        if not os.path.exists(dest_jar):
            self.after(0, lambda n=jar_name: self.mods_status_label.configure(text=f"Загрузка файла: {n}...", text_color=PURPLE_LIGHT))
            dl_req = urllib.request.Request(jar_url, headers={"User-Agent": "FloppaLauncher/3.9"})
            with urllib.request.urlopen(dl_req, timeout=30) as jar_resp, open(dest_jar, "wb") as out_f:
                out_f.write(jar_resp.read())
            installed_names.append(jar_name)

        # Рекурсивно устанавливаем все обязательные (required) и вложенные (embedded) доп. моды
        for dep in version_obj.get("dependencies", []):
            dep_type = dep.get("dependency_type")
            if dep_type in ("required", "embedded"):
                dep_proj_id = dep.get("project_id")
                dep_ver_id = dep.get("version_id")
                if not dep_proj_id and dep_ver_id:
                    try:
                        v_url = f"https://api.modrinth.com/v2/version/{dep_ver_id}"
                        v_req = urllib.request.Request(v_url, headers={"User-Agent": "FloppaLauncher/3.9"})
                        with urllib.request.urlopen(v_req, timeout=15) as v_resp:
                            dep_proj_id = json.loads(v_resp.read().decode("utf-8")).get("project_id")
                    except Exception:
                        pass

                if dep_proj_id:
                    try:
                        self._install_mod_with_dependencies(dep_proj_id, mc_version, visited, installed_names, dep_ver_id, is_root=False)
                    except Exception as dep_err:
                        print(f"Не удалось скачать зависимость {dep_proj_id}:", dep_err)

    def _download_mod_worker(self, project_id: str, title: str, mc_version: str, btn: ctk.CTkButton):
        try:
            visited = set()
            installed_names = []
            self._install_mod_with_dependencies(project_id, mc_version, visited, installed_names, is_root=True)

            def on_success():
                btn.configure(text="✔ Установлен", fg_color="#2d2247")
                if len(installed_names) > 1:
                    deps_count = len(installed_names) - 1
                    self.mods_status_label.configure(
                        text=f"Установлен «{title}» + доп. моды ({deps_count} шт.)!",
                        text_color="#a855f7"
                    )
                elif len(installed_names) == 1:
                    self.mods_status_label.configure(
                        text=f"Мод «{title}» ({installed_names[0]}) успешно установлен!",
                        text_color="#a855f7"
                    )
                else:
                    self.mods_status_label.configure(
                        text=f"Мод «{title}» и все зависимости уже установлены!",
                        text_color="#a855f7"
                    )
                self.refresh_installed_mods()

            self.after(0, on_success)
        except Exception as e:
            def on_error():
                btn.configure(state="normal", text="⬇ Установить")
                self.mods_status_label.configure(text=f"Ошибка установки «{title}»: {e}", text_color="#f87171")

            self.after(0, on_error)

    def refresh_installed_mods(self):
        for widget in self.installed_mods_scroll.winfo_children():
            widget.destroy()

        os.makedirs(self.mods_dir, exist_ok=True)
        jars = [f for f in os.listdir(self.mods_dir) if f.endswith(".jar")]

        if not jars:
            ctk.CTkLabel(
                self.installed_mods_scroll, text="Папка mods пока пуста",
                font=ctk.CTkFont(size=11), text_color=TEXT_MUTED
            ).pack(anchor="w", padx=10, pady=6)
            return

        for fname in sorted(jars):
            row = ctk.CTkFrame(self.installed_mods_scroll, fg_color=BG_DARK, corner_radius=6)
            row.pack(fill="x", pady=2, padx=4)

            ctk.CTkLabel(row, text=f"🧩 {fname}", font=ctk.CTkFont(size=11), text_color="white").pack(side="left", padx=8, pady=3)
            ctk.CTkButton(
                row, text="🗑", width=28, height=22,
                fg_color="#3b1828", hover_color="#7f1d1d",
                command=lambda f=fname: self.delete_installed_mod(f)
            ).pack(side="right", padx=6, pady=2)

    def delete_installed_mod(self, fname: str):
        target = os.path.join(self.mods_dir, fname)
        if os.path.exists(target):
            try:
                os.remove(target)
                self.mods_status_label.configure(text=f"Удалён файл: {fname}", text_color=PURPLE_LIGHT)
            except Exception as e:
                self.mods_status_label.configure(text=f"Не удалось удалить {fname}: {e}", text_color="#f87171")
        self.refresh_installed_mods()

    def setup_skin_tab(self):
        ctk.CTkLabel(self.frame_skin, text="Гардероб и 2D Предпросмотр", font=ctk.CTkFont(size=22, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(self.frame_skin, text="Скин и плащ применяются только на ваш ник (остальные игроки со своими скинами)", text_color=PURPLE_LIGHT).pack(anchor="w", pady=(0, 10))

        container = ctk.CTkFrame(self.frame_skin, fg_color="transparent")
        container.pack(fill="both", expand=True)

        left_col = ctk.CTkFrame(container, fg_color="transparent")
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 12))

        skin_box = ctk.CTkFrame(left_col, fg_color=CARD_INNER, corner_radius=12, border_width=1, border_color="#382859")
        skin_box.pack(fill="x", pady=(0, 10))

        self.skin_status = ctk.CTkLabel(skin_box, text="Скин: Стандартный", font=ctk.CTkFont(size=13, weight="bold"))
        self.skin_status.pack(anchor="w", padx=16, pady=(12, 6))

        skin_btns = ctk.CTkFrame(skin_box, fg_color="transparent")
        skin_btns.pack(anchor="w", padx=16, pady=(0, 12))

        ctk.CTkButton(
            skin_btns, text="📂 Загрузить скин (.PNG)", width=180, height=34,
            fg_color=PURPLE_MAIN, hover_color=PURPLE_HOVER, command=self.select_skin
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            skin_btns, text="✖ Сбросить", width=90, height=34,
            fg_color="#2d2247", hover_color="#4c1d95", command=self.remove_skin
        ).pack(side="left")

        cape_box = ctk.CTkFrame(left_col, fg_color=CARD_INNER, corner_radius=12, border_width=1, border_color="#382859")
        cape_box.pack(fill="x", pady=4)

        self.cape_status = ctk.CTkLabel(cape_box, text="Кастомный плащ: Не установлен", font=ctk.CTkFont(size=13, weight="bold"))
        self.cape_status.pack(anchor="w", padx=16, pady=(12, 6))

        cape_btns = ctk.CTkFrame(cape_box, fg_color="transparent")
        cape_btns.pack(anchor="w", padx=16, pady=(0, 12))

        ctk.CTkButton(
            cape_btns, text="📂 Загрузить плащ (.PNG)", width=180, height=34,
            fg_color=PURPLE_MAIN, hover_color=PURPLE_HOVER, command=self.select_custom_cape
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            cape_btns, text="✖ Убрать", width=90, height=34,
            fg_color="#2d2247", hover_color="#4c1d95", command=self.remove_cape
        ).pack(side="left")

        self.cape_info_label = ctk.CTkLabel(
            left_col,
            text="Это локальный скин он не виден другим игрокам на серверах.",
            text_color=PURPLE_LIGHT, font=ctk.CTkFont(size=11), wraplength=320, justify="left"
        )
        self.cape_info_label.pack(anchor="w", pady=6)

        preview_box = ctk.CTkFrame(container, width=250, fg_color=CARD_INNER, corner_radius=12, border_width=1, border_color=PURPLE_MAIN)
        preview_box.pack(side="right", fill="y")
        preview_box.pack_propagate(False)

        ctk.CTkLabel(preview_box, text="ПРЕВЬЮ ПЕРСОНАЖА", font=ctk.CTkFont(size=12, weight="bold"), text_color=PURPLE_LIGHT).pack(pady=(10, 6))

        models_row = ctk.CTkFrame(preview_box, fg_color="transparent")
        models_row.pack(expand=True)

        skin_col = ctk.CTkFrame(models_row, fg_color="transparent")
        skin_col.pack(side="left", padx=6)
        self.skin_preview_label = ctk.CTkLabel(skin_col, text="")
        self.skin_preview_label.pack()
        ctk.CTkLabel(skin_col, text="Скин", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED).pack(pady=(4, 0))

        cape_col = ctk.CTkFrame(models_row, fg_color="transparent")
        cape_col.pack(side="left", padx=6)
        self.cape_preview_label = ctk.CTkLabel(cape_col, text="")
        self.cape_preview_label.pack()
        ctk.CTkLabel(cape_col, text="Плащ", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED).pack(pady=(4, 0))

        self.refresh_assets_ui()

    def render_skin_preview(self):
        canvas = Image.new("RGBA", (16, 32), (0, 0, 0, 0))
        if os.path.exists(self.skin_path):
            try:
                skin = Image.open(self.skin_path).convert("RGBA")
                w, h = skin.size
                canvas.paste(skin.crop((8, 8, 16, 16)), (4, 0))
                canvas.alpha_composite(skin.crop((40, 8, 48, 16)), (4, 0))
                canvas.paste(skin.crop((20, 20, 28, 32)), (4, 8))
                canvas.paste(skin.crop((44, 20, 48, 32)), (0, 8))
                canvas.paste(skin.crop((4, 20, 8, 32)), (4, 20))

                if h >= 64:
                    canvas.alpha_composite(skin.crop((20, 36, 28, 48)), (4, 8))
                    canvas.paste(skin.crop((36, 52, 40, 64)), (12, 8))
                    canvas.paste(skin.crop((20, 52, 24, 64)), (8, 20))
                else:
                    canvas.paste(skin.crop((44, 20, 48, 32)).transpose(Image.Transpose.FLIP_LEFT_RIGHT), (12, 8))
                    canvas.paste(skin.crop((4, 20, 8, 32)).transpose(Image.Transpose.FLIP_LEFT_RIGHT), (8, 20))
            except Exception:
                self._draw_placeholder_skin(canvas)
        else:
            self._draw_placeholder_skin(canvas)

        scaled = canvas.resize((92, 184), Image.Resampling.NEAREST)
        self.skin_ctk_img = ctk.CTkImage(light_image=scaled, dark_image=scaled, size=(92, 184))
        self.skin_preview_label.configure(image=self.skin_ctk_img)

    def _draw_placeholder_skin(self, canvas):
        draw = ImageDraw.Draw(canvas)
        draw.rectangle((4, 0, 11, 7), fill=(185, 140, 110, 255))
        draw.rectangle((4, 1, 11, 2), fill=(65, 42, 28, 255))
        draw.rectangle((5, 4, 6, 4), fill=(255, 255, 255, 255))
        draw.rectangle((9, 4, 10, 4), fill=(255, 255, 255, 255))
        draw.rectangle((4, 8, 11, 19), fill=(139, 92, 246, 255))
        draw.rectangle((0, 8, 3, 19), fill=(185, 140, 110, 255))
        draw.rectangle((12, 8, 15, 19), fill=(185, 140, 110, 255))
        draw.rectangle((4, 20, 11, 31), fill=(45, 35, 75, 255))

    def render_cape_preview(self):
        if os.path.exists(self.cape_path):
            try:
                cape_tex = Image.open(self.cape_path).convert("RGBA")
                w, h = cape_tex.size
                if w == 22 and h == 17:
                    front_cape = cape_tex.crop((1, 1, 11, 17))
                else:
                    cape_64 = cape_tex.resize((64, 32), Image.Resampling.NEAREST)
                    front_cape = cape_64.crop((1, 1, 11, 17))
                scaled = front_cape.resize((96, 154), Image.Resampling.NEAREST)
                self.cape_ctk_img = ctk.CTkImage(light_image=scaled, dark_image=scaled, size=(96, 154))
                self.cape_preview_label.configure(image=self.cape_ctk_img, text="")
                return
            except Exception:
                pass

        empty_cape = Image.new("RGBA", (96, 154), (20, 15, 32, 255))
        draw = ImageDraw.Draw(empty_cape)
        draw.rectangle((0, 0, 95, 153), outline=(65, 48, 99, 255), width=2)
        self.cape_ctk_img = ctk.CTkImage(light_image=empty_cape, dark_image=empty_cape, size=(96, 154))
        self.cape_preview_label.configure(image=self.cape_ctk_img, text="Нет плаща", text_color=TEXT_MUTED)

    def refresh_assets_ui(self):
        if os.path.exists(self.skin_path):
            self.skin_status.configure(text="Скин: Установлен (skin.png)", text_color=PURPLE_LIGHT)
        else:
            self.skin_status.configure(text="Скин: Стандартный", text_color="white")

        if os.path.exists(self.cape_path):
            self.cape_status.configure(text="Кастомный плащ: Установлен", text_color=PURPLE_LIGHT)
        else:
            self.cape_status.configure(text="Кастомный плащ: Не установлен", text_color="white")

        self.render_skin_preview()
        self.render_cape_preview()

    def select_skin(self):
        file = filedialog.askopenfilename(title="Выберите скин (PNG)", filetypes=[("PNG Images", "*.png")])
        if file:
            img = Image.open(file).convert("RGBA")
            if img.size == (64, 32):
                modern_skin = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
                modern_skin.paste(img, (0, 0))
                modern_skin.paste(img.crop((0, 16, 16, 32)), (16, 48))
                modern_skin.paste(img.crop((40, 16, 56, 32)), (32, 48))
                modern_skin.save(self.skin_path)
            else:
                img.save(self.skin_path)

            self.skin_status.configure(text=f"Скин: {os.path.basename(file)}", text_color=PURPLE_LIGHT)
            self.render_skin_preview()

    def remove_skin(self):
        if os.path.exists(self.skin_path):
            os.remove(self.skin_path)
        self.refresh_assets_ui()

    def select_custom_cape(self):
        file = filedialog.askopenfilename(title="Выберите кастомный плащ (PNG)", filetypes=[("PNG Images", "*.png")])
        if file:
            img = Image.open(file).convert("RGBA")
            if img.size == (22, 17):
                cape_64 = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
                cape_64.paste(img, (0, 0))
                cape_64.save(self.cape_path)
            else:
                img.resize((64, 32), Image.Resampling.NEAREST).save(self.cape_path)

            self.cape_status.configure(text=f"Кастомный плащ: {os.path.basename(file)}", text_color=PURPLE_LIGHT)
            self.render_cape_preview()

    def remove_cape(self):
        if os.path.exists(self.cape_path):
            os.remove(self.cape_path)
        self.refresh_assets_ui()

    def setup_tweak_tab(self):
        ctk.CTkLabel(self.frame_tweak, text="Utility / PvP Меню", font=ctk.CTkFont(size=22, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(self.frame_tweak, text="Легальные твики конфигурации игры (безопасно для любых серверов)", text_color=PURPLE_LIGHT).pack(anchor="w", pady=(0, 12))

        tweak_box = ctk.CTkFrame(self.frame_tweak, fg_color=CARD_INNER, corner_radius=12, border_width=1, border_color="#382859")
        tweak_box.pack(fill="both", expand=True, pady=4)

        self.var_fullbright = ctk.BooleanVar(value=self.config_data.get("fullbright", True))
        self.var_no_hurtcam = ctk.BooleanVar(value=self.config_data.get("no_hurtcam", True))
        self.var_fps_boost = ctk.BooleanVar(value=self.config_data.get("fps_boost", False))
        self.var_raw_input = ctk.BooleanVar(value=self.config_data.get("raw_input", True))

        self.add_tweak_switch(tweak_box, "💡 Fullbright (Вечное ночное зрение)", "Ставит гамму 10.0 — в темных пещерах светло без факелов и модов.", self.var_fullbright)
        self.add_tweak_switch(tweak_box, "🎯 No Hurt Cam (Без тряски экрана)", "Убирает дергание камеры при получении урона в PvP.", self.var_no_hurtcam)
        self.add_tweak_switch(tweak_box, "🚀 FPS Boost Пресет", "Оптимизирует частицы, облака и прорисовку для максимального FPS.", self.var_fps_boost)
        self.add_tweak_switch(tweak_box, "🖱️ Raw Mouse Input (Прямой ввод мыши)", "Отключает акселерацию Windows для точной наводки.", self.var_raw_input)

    def add_tweak_switch(self, parent, title, desc, variable):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=9)

        text_col = ctk.CTkFrame(row, fg_color="transparent")
        text_col.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(text_col, text=title, font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(text_col, text=desc, font=ctk.CTkFont(size=11), text_color=TEXT_MUTED).pack(anchor="w")

        ctk.CTkSwitch(
            row, text="", variable=variable, width=46,
            progress_color=PURPLE_MAIN, button_color="white", command=self.save_config
        ).pack(side="right")

    def ensure_cape_mod_installed(self, mc_version: str):
        os.makedirs(self.mods_dir, exist_ok=True)

        csl_root = os.path.join(self.minecraft_dir, "CustomSkinLoader")
        os.makedirs(os.path.join(csl_root, "LocalSkin", "skins"), exist_ok=True)
        os.makedirs(os.path.join(csl_root, "LocalSkin", "capes"), exist_ok=True)

        csl_cfg_path = os.path.join(csl_root, "CustomSkinLoader.json")
        csl_config = {
            "version": "14.20",
            "buildNumber": 0,
            "loadlist": [
                {
                    "name": "FloppaLocal",
                    "type": "Legacy",
                    "checkPNG": False,
                    "skin": "LocalSkin/skins/{USERNAME}.png",
                    "cape": "LocalSkin/capes/{USERNAME}.png",
                    "elytra": "LocalSkin/capes/{USERNAME}.png"
                },
                {
                    "name": "Mojang",
                    "type": "MojangAPI"
                }
            ],
            "enableDynamicSkull": True,
            "enableTransparentSkin": True,
            "forceLoadAllTextures": True,
            "enableCape": True
        }
        with open(csl_cfg_path, "w", encoding="utf-8") as f:
            json.dump(csl_config, f, indent=2)

        expected_prefix = f"CustomSkinLoader_Fabric-{mc_version}-"
        for fname in os.listdir(self.mods_dir):
            if fname.startswith(expected_prefix) and fname.endswith(".jar"):
                return

        for fname in os.listdir(self.mods_dir):
            if fname.startswith("CustomSkinLoader_Fabric-") and fname.endswith(".jar"):
                try:
                    os.remove(os.path.join(self.mods_dir, fname))
                except Exception:
                    pass

        api_url = (
            f"https://api.modrinth.com/v2/project/customskinloader/version"
            f"?loaders=%5B%22fabric%22%5D&game_versions=%5B%22{mc_version}%22%5D"
        )
        req = urllib.request.Request(api_url, headers={"User-Agent": "FloppaLauncher/3.9"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            versions_data = json.loads(resp.read().decode("utf-8"))

        if versions_data:
            files = versions_data[0].get("files", [])
            if files:
                jar_url = files[0]["url"]
                jar_name = files[0]["filename"]
                dest_jar = os.path.join(self.mods_dir, jar_name)
                dl_req = urllib.request.Request(jar_url, headers={"User-Agent": "FloppaLauncher/3.9"})
                with urllib.request.urlopen(dl_req, timeout=30) as jar_resp, open(dest_jar, "wb") as out_f:
                    out_f.write(jar_resp.read())

    def apply_personal_skin_and_cape(self):
        old_pack_dir = os.path.join(self.minecraft_dir, "resourcepacks", "FloppaCustomPack")
        if os.path.exists(old_pack_dir):
            shutil.rmtree(old_pack_dir, ignore_errors=True)

        username = self.username_entry.get().strip() or "BigFloppa"
        csl_skins = os.path.join(self.minecraft_dir, "CustomSkinLoader", "LocalSkin", "skins")
        csl_capes = os.path.join(self.minecraft_dir, "CustomSkinLoader", "LocalSkin", "capes")
        os.makedirs(csl_skins, exist_ok=True)
        os.makedirs(csl_capes, exist_ok=True)

        for folder in (csl_skins, csl_capes):
            for fname in os.listdir(folder):
                if fname.endswith(".png"):
                    try:
                        os.remove(os.path.join(folder, fname))
                    except Exception:
                        pass

        if os.path.exists(self.skin_path):
            shutil.copy(self.skin_path, os.path.join(csl_skins, f"{username}.png"))

        if os.path.exists(self.cape_path):
            shutil.copy(self.cape_path, os.path.join(csl_capes, f"{username}.png"))

    def apply_legal_tweaks(self):
        options_file = os.path.join(self.minecraft_dir, "options.txt")
        lines = []
        if os.path.exists(options_file):
            with open(options_file, "r", encoding="utf-8") as f:
                lines = f.readlines()

        settings = {}
        for line in lines:
            if ":" in line:
                k, v = line.strip().split(":", 1)
                settings[k] = v

        settings["gamma"] = "10.0" if self.var_fullbright.get() else "1.0"
        settings["damageTiltStrength"] = "0.0" if self.var_no_hurtcam.get() else "1.0"
        settings["rawMouseInput"] = "true" if self.var_raw_input.get() else "false"

        if self.var_fps_boost.get():
            settings["renderDistance"] = "8"
            settings["particles"] = "2"
            settings["renderClouds"] = "false"

        if "resourcePacks" in settings and "FloppaCustomPack" in settings["resourcePacks"]:
            settings["resourcePacks"] = '["vanilla"]'

        with open(options_file, "w", encoding="utf-8") as f:
            for k, v in settings.items():
                f.write(f"{k}:{v}\n")

    def set_status(self, text: str, color: str = PURPLE_LIGHT, wrap: int = 0):
        self.after(0, lambda: self.status_label.configure(text=text, text_color=color, wraplength=wrap))

    def load_versions(self):
        try:
            versions = minecraft_launcher_lib.utils.get_version_list()
            releases = [v["id"] for v in versions if v["type"] == "release"]
            if releases:
                top_releases = releases[:30]
                saved_v = self.config_data.get("version")
                target_v = saved_v if saved_v in top_releases else top_releases[0]

                def update_ui():
                    self.version_menu.configure(values=top_releases)
                    self.version_var.set(target_v)

                self.after(0, update_ui)
        except Exception:
            if not self.config_data.get("version"):
                self.after(0, lambda: self.version_var.set("Нет сети"))

    def start_launch_thread(self):
        mc_version = self.version_var.get()
        if mc_version in ("Загрузка...", "Нет сети", ""):
            self.set_status("Сначала дождитесь загрузки списка версий!", "#f87171")
            return

        self.save_config()
        self.play_button.configure(state="disabled")
        threading.Thread(target=self.launch_game, daemon=True).start()

    def launch_game(self):
        username = self.username_entry.get().strip() or "BigFloppa"
        mc_version = self.version_var.get()
        ram_gb = int(self.ram_slider.get())

        progress_state = {"max": 100}
        callback = {
            "setStatus": lambda s: self.set_status(s, PURPLE_LIGHT),
            "setProgress": lambda p: self.after(
                0, lambda val=(p / progress_state["max"] if progress_state["max"] else 0): self.progress_bar.set(val)
            ),
            "setMax": lambda m: progress_state.update({"max": m})
        }

        try:
            self.set_status(f"Проверка файлов Minecraft {mc_version}...")
            minecraft_launcher_lib.install.install_minecraft_version(mc_version, self.minecraft_dir, callback=callback)

            if not minecraft_launcher_lib.fabric.is_minecraft_version_supported(mc_version):
                raise RuntimeError(f"Fabric не поддерживает версию {mc_version}")

            self.set_status(f"Установка Fabric для {mc_version}...")
            minecraft_launcher_lib.fabric.install_fabric(mc_version, self.minecraft_dir, callback=callback)

            launch_version_id = mc_version
            installed = minecraft_launcher_lib.utils.get_installed_versions(self.minecraft_dir)
            fabric_versions = [
                v["id"] for v in installed
                if v["id"].startswith("fabric-loader-") and v["id"].endswith(f"-{mc_version}")
            ]
            if fabric_versions:
                launch_version_id = fabric_versions[-1]

            if os.path.exists(self.cape_path) or os.path.exists(self.skin_path):
                self.set_status("Настройка CustomSkinLoader для вашего ника...")
                try:
                    self.ensure_cape_mod_installed(mc_version)
                except Exception as mod_err:
                    print("Не удалось скачать CustomSkinLoader:", mod_err)

            self.set_status("Применение персонального скина и настроек...")
            self.apply_personal_skin_and_cape()
            self.apply_legal_tweaks()

            options = {
                "username": username,
                "uuid": str(uuid.uuid3(uuid.NAMESPACE_DNS, username)),
                "token": "",
                "jvmArguments": [f"-Xmx{ram_gb}G", f"-Xms{ram_gb}G"]
            }

            self.set_status(f"Запуск {launch_version_id}...")
            cmd = minecraft_launcher_lib.command.get_minecraft_command(launch_version_id, self.minecraft_dir, options)
            subprocess.Popen(cmd, cwd=self.minecraft_dir)

            self.set_status("Fabric успешно запущен!", "#a855f7")
        except Exception as e:
            print("ОШИБКА ЗАПУСКА:", e)
            self.set_status(f"Ошибка: {str(e)}", "#f87171", wrap=540)
        finally:
            self.after(0, lambda: self.play_button.configure(state="normal"))
            self.after(0, lambda: self.progress_bar.set(0))


if __name__ == "__main__":
    try:
        app = FloppaLauncher()
        app.mainloop()
    except Exception:
        err_text = traceback.format_exc()
        os.makedirs("C:\\FloppaLauncher_Data", exist_ok=True)
        with open("C:\\FloppaLauncher_Data\\crash.log", "w", encoding="utf-8") as f:
            f.write(err_text)
        try:
            messagebox.showerror("FloppaLauncher Crash", err_text)
        except Exception:
            pass
