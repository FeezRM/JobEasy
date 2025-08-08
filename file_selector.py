import tkinter as tk
from tkinter import filedialog


def select_resume_file():
    root = tk.Tk()
    root.withdraw()  # Hide main window
    file_path = filedialog.askopenfilename(
        title="Select your resume", filetypes=[("Documents", "*.pdf *.docx")]
    )
    return file_path
