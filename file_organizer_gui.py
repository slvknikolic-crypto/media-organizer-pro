import os
import shutil
import hashlib
import threading
import subprocess
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from tkinter import ttk

MEDIA_EXTENSIONS = (
    ".jpg", ".jpeg", ".jpe", ".png", ".webp", ".bmp", ".gif",
    ".tiff", ".tif", ".heic", ".heif", ".avif", ".jfif",
    ".mp4", ".mov", ".m4v", ".avi", ".mkv", ".wmv", ".3gp", ".mts", ".m2ts"
)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def unique_dest_path(dest_folder: str, original_name: str) -> str:
    base, ext = os.path.splitext(original_name)
    candidate = os.path.join(dest_folder, original_name)
    i = 1
    while os.path.exists(candidate):
        candidate = os.path.join(dest_folder, f"{base}_{i}{ext}")
        i += 1
    return candidate


class MediaOrganizerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Media Organizer Pro")
        self.root.geometry("850x680")
        self.root.minsize(780, 620)

        self.source_folders = []
        self.output_root = tk.StringVar()
        self.last_output_folder = None
        self.is_running = False

        self.setup_style()
        self.build_ui()

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", font=("Segoe UI", 10), padding=7)
        style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10))
        style.configure("Status.TLabel", font=("Segoe UI", 10, "bold"))
        style.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"))

    def build_ui(self):
        main_frame = ttk.Frame(self.root, padding=18)
        main_frame.pack(fill="both", expand=True)

        header = ttk.Frame(main_frame)
        header.pack(fill="x", pady=(0, 15))

        ttk.Label(header, text="Media Organizer Pro", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Sort photos and videos, separate unique files from duplicates, and keep originals safe.",
            style="Subtitle.TLabel"
        ).pack(anchor="w", pady=(4, 0))

        source_frame = ttk.LabelFrame(main_frame, text="1. Select source folders", padding=12)
        source_frame.pack(fill="x", pady=8)

        self.source_listbox = tk.Listbox(source_frame, height=5, font=("Segoe UI", 10))
        self.source_listbox.pack(side="left", fill="both", expand=True)

        source_buttons = ttk.Frame(source_frame)
        source_buttons.pack(side="right", padx=(12, 0), fill="y")

        ttk.Button(source_buttons, text="Add folder", command=self.add_source_folder).pack(fill="x", pady=3)
        ttk.Button(source_buttons, text="Remove selected", command=self.remove_selected_folder).pack(fill="x", pady=3)
        ttk.Button(source_buttons, text="Clear list", command=self.clear_source_folders).pack(fill="x", pady=3)

        output_frame = ttk.LabelFrame(main_frame, text="2. Select output location", padding=12)
        output_frame.pack(fill="x", pady=8)

        ttk.Entry(output_frame, textvariable=self.output_root, font=("Segoe UI", 10)).pack(side="left", fill="x", expand=True)
        ttk.Button(output_frame, text="Choose", command=self.choose_output_folder).pack(side="right", padx=(10, 0))

        action_frame = ttk.LabelFrame(main_frame, text="3. Start", padding=12)
        action_frame.pack(fill="x", pady=8)

        self.start_button = ttk.Button(action_frame, text="Start sorting", command=self.start_sorting)
        self.start_button.pack(side="left")

        self.open_output_button = ttk.Button(action_frame, text="Open output folder", command=self.open_output_folder, state="disabled")
        self.open_output_button.pack(side="left", padx=10)

        self.status_label = ttk.Label(action_frame, text="Ready", style="Status.TLabel")
        self.status_label.pack(side="left", padx=12)

        self.progress_bar = ttk.Progressbar(main_frame, mode="determinate")
        self.progress_bar.pack(fill="x", pady=(6, 12))

        info_frame = ttk.LabelFrame(main_frame, text="Important", padding=10)
        info_frame.pack(fill="x", pady=6)
        ttk.Label(
            info_frame,
            text="This program copies files into Unique and Duplicates folders. It does NOT delete your original files.",
            style="Subtitle.TLabel"
        ).pack(anchor="w")

        log_frame = ttk.LabelFrame(main_frame, text="Log", padding=10)
        log_frame.pack(fill="both", expand=True, pady=8)

        self.log_box = scrolledtext.ScrolledText(log_frame, height=14, font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=True)

    def safe_ui(self, func):
        self.root.after(0, func)

    def add_log(self, text):
        def update():
            self.log_box.insert(tk.END, text + "\n")
            self.log_box.see(tk.END)
        self.safe_ui(update)

    def set_status(self, text):
        self.safe_ui(lambda: self.status_label.config(text=text))

    def add_source_folder(self):
        folder = filedialog.askdirectory(title="Choose source folder")
        if folder and folder not in self.source_folders:
            self.source_folders.append(folder)
            self.source_listbox.insert(tk.END, folder)

    def remove_selected_folder(self):
        selected = self.source_listbox.curselection()
        if selected:
            index = selected[0]
            self.source_listbox.delete(index)
            self.source_folders.pop(index)

    def clear_source_folders(self):
        self.source_folders.clear()
        self.source_listbox.delete(0, tk.END)

    def choose_output_folder(self):
        folder = filedialog.askdirectory(title="Choose output location")
        if folder:
            folder_name = f"SortedMedia_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}"
            self.output_root.set(os.path.join(folder, folder_name))

    def open_output_folder(self):
        if self.last_output_folder and os.path.exists(self.last_output_folder):
            os.startfile(self.last_output_folder)
        else:
            messagebox.showinfo("Info", "No output folder available yet.")

    def start_sorting(self):
        if self.is_running:
            messagebox.showinfo("Info", "Program is already running.")
            return

        if not self.source_folders:
            messagebox.showwarning("Missing folders", "Please add at least one source folder.")
            return

        if not self.output_root.get():
            messagebox.showwarning("Missing output", "Please choose an output folder.")
            return

        self.is_running = True
        self.last_output_folder = self.output_root.get()
        self.start_button.config(state="disabled")
        self.open_output_button.config(state="disabled")
        self.log_box.delete("1.0", tk.END)
        self.progress_bar["value"] = 0
        self.set_status("Starting...")

        thread = threading.Thread(target=self.sort_media, daemon=True)
        thread.start()

    def finish_ui(self):
        self.is_running = False
        self.start_button.config(state="normal")
        self.open_output_button.config(state="normal")

    def sort_media(self):
        output_root = self.output_root.get()
        unique_dir = os.path.join(output_root, "Unique")
        dup_dir = os.path.join(output_root, "Duplicates")
        os.makedirs(unique_dir, exist_ok=True)
        os.makedirs(dup_dir, exist_ok=True)

        log_path = os.path.join(output_root, f"sort_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        size_buckets = {}
        total_candidates = 0

        try:
            with open(log_path, "w", encoding="utf-8") as log:
                log.write("Media Organizer Pro log\n")
                log.write(f"Started: {datetime.now()}\n\n")

                self.add_log("Scanning source folders...")
                self.set_status("Scanning...")

                for folder in self.source_folders:
                    if not os.path.exists(folder):
                        log.write(f"[WARN] Folder not found: {folder}\n")
                        self.add_log(f"WARN: Folder not found: {folder}")
                        continue

                    for root, _, files in os.walk(folder):
                        for file in files:
                            if file.lower().endswith(MEDIA_EXTENSIONS):
                                src_path = os.path.join(root, file)
                                try:
                                    size = os.path.getsize(src_path)
                                    size_buckets.setdefault(size, []).append(src_path)
                                    total_candidates += 1
                                except Exception as e:
                                    log.write(f"[ERROR] Stat failed {src_path}: {e}\n")

                log.write(f"Candidates: {total_candidates}\n\n")
                self.add_log(f"Found media files: {total_candidates}")

                if total_candidates == 0:
                    self.set_status("No media files found")
                    messagebox.showinfo("Info", "No media files found.")
                    self.safe_ui(self.finish_ui)
                    return

                self.safe_ui(lambda: self.progress_bar.config(maximum=total_candidates))

                seen_hash_to_first_path = {}
                unique_count = 0
                dup_count = 0
                error_count = 0
                processed = 0

                for _, paths in size_buckets.items():
                    for src_path in paths:
                        processed += 1
                        try:
                            file_hash = sha256_file(src_path)
                            filename = os.path.basename(src_path)

                            if file_hash not in seen_hash_to_first_path:
                                dest_path = unique_dest_path(unique_dir, filename)
                                shutil.copy2(src_path, dest_path)
                                seen_hash_to_first_path[file_hash] = src_path
                                unique_count += 1
                                log.write(f"[UNIQUE] {src_path} -> {dest_path}\n")
                            else:
                                dest_path = unique_dest_path(dup_dir, filename)
                                shutil.copy2(src_path, dest_path)
                                dup_count += 1
                                first = seen_hash_to_first_path[file_hash]
                                log.write(f"[DUP] {src_path} -> {dest_path} (same as {first})\n")
                        except Exception as e:
                            error_count += 1
                            log.write(f"[ERROR] {src_path}: {e}\n")

                        if processed % 20 == 0 or processed == total_candidates:
                            self.safe_ui(lambda p=processed: self.progress_bar.config(value=p))
                            self.set_status(f"Processed {processed}/{total_candidates}")

                        if processed % 100 == 0:
                            self.add_log(f"Processed: {processed} | Unique: {unique_count} | Duplicates: {dup_count} | Errors: {error_count}")

                log.write("\n--- Summary ---\n")
                log.write(f"Unique copied: {unique_count}\n")
                log.write(f"Duplicates copied: {dup_count}\n")
                log.write(f"Errors: {error_count}\n")
                log.write(f"Finished: {datetime.now()}\n")

                self.add_log("\nFinished successfully.")
                self.add_log(f"Unique copied: {unique_count}")
                self.add_log(f"Duplicates copied: {dup_count}")
                self.add_log(f"Errors: {error_count}")
                self.add_log(f"Output folder: {output_root}")
                self.add_log(f"Log file: {log_path}")

                self.set_status("Finished")
                self.safe_ui(lambda: messagebox.showinfo("Done", f"Finished!\n\nUnique: {unique_count}\nDuplicates: {dup_count}\nErrors: {error_count}"))

        except Exception as e:
            self.add_log(f"FATAL ERROR: {e}")
            self.safe_ui(lambda: messagebox.showerror("Error", str(e)))
        finally:
            self.safe_ui(self.finish_ui)


if __name__ == "__main__":
    root = tk.Tk()
    app = MediaOrganizerGUI(root)
    root.mainloop()
