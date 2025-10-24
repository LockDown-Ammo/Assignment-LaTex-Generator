import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import yaml
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from generator import generate_pdf_from_yaml
from output_capture import capture_cpp_output, capture_cpp_output_text


class AssignmentUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Assignment YAML Generator")
        self.root.geometry("850x650")

        # --- Data ---
        self.yaml_data = {
            "title": "",
            "name": "",
            "roll_no": "",
            "sets": []
        }
        self.yaml_path = None
        self.project_path = None

        # --- UI Elements ---
        self.create_header_section()
        self.create_set_section()
        self.create_buttons()

    # ------------------ HEADER ------------------
    def create_header_section(self):
        frame = ttk.LabelFrame(self.root, text="Assignment Info", padding=10)
        frame.pack(fill="x", padx=10, pady=10)

        ttk.Label(frame, text="Title:").grid(row=0, column=0, sticky="e")
        self.title_entry = ttk.Entry(frame, width=60)
        self.title_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frame, text="Name:").grid(row=1, column=0, sticky="e")
        self.name_entry = ttk.Entry(frame, width=60)
        self.name_entry.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(frame, text="Roll No:").grid(row=2, column=0, sticky="e")
        self.roll_entry = ttk.Entry(frame, width=60)
        self.roll_entry.grid(row=2, column=1, padx=5, pady=5)

    # ------------------ SETS ------------------
    def create_set_section(self):
        self.set_frame = ttk.LabelFrame(self.root, text="Sets", padding=10)
        self.set_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.set_listbox = tk.Listbox(self.set_frame, height=10)
        self.set_listbox.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self.set_listbox.bind("<Double-Button-1>", self.edit_set)

        btn_frame = ttk.Frame(self.set_frame)
        btn_frame.pack(side="right", fill="y", padx=5)
        ttk.Button(btn_frame, text="Add Set", command=self.add_set).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Edit Set", command=self.edit_selected_set).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Remove Set", command=self.remove_set).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Reorder Sets", command=self.reorder_set).pack(fill="x", pady=2)

    # ------------------ BUTTONS ------------------
    def create_buttons(self):
        frame = ttk.Frame(self.root)
        frame.pack(fill="x", padx=10, pady=10)

        ttk.Button(frame, text="Load Project Folder", command=self.load_project).pack(side="left", padx=5)
        ttk.Button(frame, text="Save YAML", command=self.save_yaml).pack(side="left", padx=5)
        ttk.Button(frame, text="Generate Latex", command=self.generate).pack(side="left", padx=5)
        ttk.Button(frame, text="Exit", command=self.root.quit).pack(side="right", padx=5)

    # ------------------ PROJECT ------------------
    def load_project(self):
        folder = filedialog.askdirectory(title="Select Project Folder")
        if not folder:
            return

        self.yaml_path = os.path.join(folder, "assignment_data.yaml").replace('\\', '/')
        self.project_path = folder

        if os.path.exists(self.yaml_path):
            with open(self.yaml_path, "r", encoding="utf-8") as f:
                self.yaml_data = yaml.safe_load(f) or {}
        else:
            self.yaml_data = {"title": "", "name": "", "roll_no": "", "sets": []}
            messagebox.showinfo("New File", "No YAML found. New file will be created.")

        self.refresh()

    # ------------------ SET HANDLING ------------------
    def refresh(self):
        self.title_entry.delete(0, "end")
        self.name_entry.delete(0, "end")
        self.roll_entry.delete(0, "end")

        self.title_entry.insert(0, self.yaml_data.get("title", ""))
        self.name_entry.insert(0, self.yaml_data.get("name", ""))
        self.roll_entry.insert(0, self.yaml_data.get("roll_no", ""))

        self.set_listbox.delete(0, "end")
        for s in self.yaml_data.get("sets", []):
            self.set_listbox.insert("end", s["name"])

    def add_set(self):
        name = simpledialog.askstring("Add Set", "Enter set name (e.g., SET 1):")
        if name:
            number = simpledialog.askinteger("Add Set", "Enter set number (e.g., 1):")
            new_set = {"name": name, "number": number, "questions": []}
            self.yaml_data["sets"].append(new_set)
            self.refresh()
            self.edit_set_by_index(len(self.yaml_data["sets"]) - 1)

    def edit_selected_set(self):
        index = self.set_listbox.curselection()
        if index:
            self.edit_set_by_index(index[0])
        else:
            messagebox.showwarning("Select Set", "Please select a set to edit.")

    def edit_set(self, event):
        index = self.set_listbox.curselection()
        if index:
            self.edit_set_by_index(index[0])

    def edit_set_by_index(self, idx):
        EditSetWindow(self, idx)

    def remove_set(self):
        index = self.set_listbox.curselection()
        if not index:
            messagebox.showwarning("Select Set", "Please select a set to remove.")
            return
        idx = index[0]
        del self.yaml_data["sets"][idx]
        self.refresh()
        
    def reorder_set(self):
        ReorderEditor(self)

    # ------------------ SAVE ------------------
    def save_yaml(self):
        if not self.yaml_path:
            messagebox.showwarning("No Project", "Please select a project folder first.")
            return

        self.yaml_data["title"] = self.title_entry.get()
        self.yaml_data["name"] = self.name_entry.get()
        self.yaml_data["roll_no"] = self.roll_entry.get()

        with open(self.yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(self.yaml_data, f, sort_keys=False, allow_unicode=True)

        messagebox.showinfo("Saved", f"YAML saved to:\n{self.yaml_path}")
        
    # ------------------ GENERATE ------------------
    def generate(self):
        if not self.project_path:
            messagebox.showwarning("No Project", "Please select a project folder first.")
            return

        self.save_yaml()
        generate_pdf_from_yaml(self.yaml_path, os.path.join(self.project_path, 'Assignment').replace('\\', '/'))


# ------------------ SET EDITOR WINDOW ------------------
class EditSetWindow:
    def __init__(self, parent: AssignmentUI, set_index: int):
        self.parent = parent
        self.set_index = set_index
        self.set_data = self.parent.yaml_data["sets"][set_index]

        self.win = tk.Toplevel(self.parent.root)
        self.win.title(f"Edit {self.set_data['name']}")
        self.win.geometry("800x600")

        self.q_list = tk.Listbox(self.win, height=15)
        self.q_list.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self.q_list.bind("<Double-Button-1>", self.edit_question)

        btn_frame = ttk.Frame(self.win)
        btn_frame.pack(side="right", fill="y", padx=5)
        ttk.Button(btn_frame, text="Add Question", command=self.add_question).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Edit Question", command=self.edit_selected_question).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Remove Question", command=self.remove_question).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Reorder Questions", command=self.reorder_questions).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Close", command=self.win.destroy).pack(fill="x", pady=5)

        self.refresh()

    def refresh(self):
        self.q_list.delete(0, "end")
        for q in self.set_data["questions"]:
            self.q_list.insert("end", q["text"][:80])

    def add_question(self):
        QuestionEditor(self, None)

    def edit_selected_question(self):
        idx = self.q_list.curselection()
        if idx:
            QuestionEditor(self, idx[0])

    def edit_question(self, event):
        idx = self.q_list.curselection()
        if idx:
            QuestionEditor(self, idx[0])

    def remove_question(self):
        idx = self.q_list.curselection()
        if idx:
            del self.set_data["questions"][idx[0]]
            self.refresh()
            
    def reorder_questions(self):
        ReorderEditor(self)


# ------------------ QUESTION EDITOR WINDOW ------------------
class QuestionEditor:
    def __init__(self, parent: EditSetWindow, index: int):
        self.parent = parent
        self.index = index
        self.win = tk.Toplevel(parent.win)
        self.win.title("Edit Question")
        self.win.geometry("800x750")

        ttk.Label(self.win, text="Question Text:").pack(anchor="w", padx=10)
        self.text_box = tk.Text(self.win, height=1)
        self.text_box.pack(fill="x", padx=10, pady=5)

        ttk.Label(self.win, text="Code:").pack(anchor="w", padx=10)
        self.code_box = tk.Text(self.win, height=10)
        self.code_box.pack(fill="x", padx=10, pady=5)
           
        ttk.Label(self.win, text="Input:").pack(anchor="w", padx=10)
        self.input_box = tk.Text(self.win, height=3)
        self.input_box.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(self.win, text="Output:").pack(anchor="w", padx=10)
        self.output_box = tk.Text(self.win, height=3)
        self.output_box.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(self.win, text="Image path:").pack(anchor="w", padx=10)
        self.image_path_box = tk.Text(self.win, height=1, state="disabled")
        self.image_path_box.pack(fill="x", padx=10, pady=5)
        
        ttk.Button(self.win, text="Run and Capture Screenshot", command=self.capture_output_image).pack(pady=5)
        ttk.Button(self.win, text="Capture Output", command=self.capture_output).pack(pady=5)
        ttk.Button(self.win, text="Attach Image", command=self.attach_image).pack(pady=5)
        self.image_path = None
        self.generated_image = False

        ttk.Button(self.win, text="Save", command=self.save).pack(pady=5)

        # load existing question if editing
        if index is not None:
            q = self.parent.set_data["questions"][index]
            self.text_box.insert("1.0", q.get("text", ""))
            self.code_box.insert("1.0", q.get("code", ""))
            self.input_box.insert("1.0", q.get("input", ""))
            self.output_box.insert("1.0", q.get("output", ""))
            self.image_path = q.get("image")
            if self.image_path:
                self.image_path_box.config(state="normal")
                self.image_path_box.insert("1.0", self.image_path)
                self.image_path_box.config(state="disabled")
                

    def attach_image(self):
        path = filedialog.askopenfilename(title="Select Image", filetypes=[("Images", "*.png;*.jpg;*.jpeg")])
        if path:
            self.image_path = path
            self.generated_image = False
            messagebox.showinfo("Attached", f"Image attached:\n{path}")
            self.image_path_box.config(state="normal")
            self.image_path_box.insert("1.0", self.image_path)
            self.image_path_box.config(state="disabled")
            self.win.lift()
            
    def capture_output_image(self):
        code = self.code_box.get("1.0", "end").strip()
        if not code:
            messagebox.showerror("Error", "No code to capture.")
            return
        
        images_dir = Path(self.parent.parent.project_path) / "images"
        images_dir.mkdir(exist_ok=True)

        tmp_cpp = Path(tempfile.gettempdir()) / "temp_code.cpp"
        tmp_cpp.write_text(code, encoding="utf-8")
        exe_path = tmp_cpp.with_suffix(".exe")

        # --- Compile ---
        compile_proc = subprocess.run(
            ["g++", str(tmp_cpp), "-o", str(exe_path)],
            capture_output=True,
            text=True
        )
        if compile_proc.returncode != 0:
            messagebox.showerror("Error", f"Compilation failed:\n{compile_proc.stderr}")
            return

        try:
            image_abs_path = capture_cpp_output(exe_path, images_dir)
            image_rel_path = image_abs_path.relative_to(self.parent.parent.project_path).as_posix()
            self.image_path = image_rel_path
            self.generated_image = True
            self.image_path_box.config(state="normal")
            self.image_path_box.delete("1.0", "end")
            self.image_path_box.insert("1.0", image_rel_path)
            self.image_path_box.config(state="disabled")
        except Exception as e:
            messagebox.showerror("Error", str(e))
        self.win.lift()

    def save(self):
        q_data = {
            "text": self.text_box.get("1.0", "end").strip(),
            "code": self.code_box.get("1.0", "end").strip(),
            "input": self.input_box.get("1.0", "end").strip(),
            "output": self.output_box.get("1.0", "end").strip(),
            "image": self.image_path
        }
        
        if self.image_path and not self.generated_image:
            image_dir = os.path.join(self.parent.parent.project_path, 'images')
            os.makedirs(image_dir, exist_ok=True)
            name = str(time.time_ns())
            img_type = self.image_path.split('.')[-1] if self.image_path else None
            i = 0
            while os.path.exists(os.path.join(image_dir, f"{name}.{img_type}")):
                name = str(time.time_ns()) + f"_{i}"
                i += 1
            shutil.copy2(self.image_path, os.path.join(image_dir, f"{name}.{img_type}"))
            q_data["image"] = os.path.join('images', f"{name}.{img_type}").replace('\\', '/')

        if self.index is None:
            self.parent.set_data["questions"].append(q_data)
        else:
            self.parent.set_data["questions"][self.index] = q_data

        self.parent.refresh()
        self.parent.win.lift()
        self.win.destroy()
        
    def capture_output(self):
        code = self.code_box.get("1.0", "end").strip()
        if not code:
            messagebox.showerror("Error", "No code to capture.")
            return

        tmp_cpp = Path(tempfile.gettempdir()) / "temp_code.cpp"
        tmp_cpp.write_text(code, encoding="utf-8")
        exe_path = tmp_cpp.with_suffix(".exe")

        # --- Compile ---
        compile_proc = subprocess.run(
            ["g++", str(tmp_cpp), "-o", str(exe_path)],
            capture_output=True,
            text=True
        )
        if compile_proc.returncode != 0:
            messagebox.showerror("Error", f"Compilation failed:\n{compile_proc.stderr}")
            return
        
        inputs = self.input_box.get("1.0", "end").strip()
        if not inputs: 
            messagebox.showerror("Error", "No inputs provided")
            return
        
        inputs = inputs.split("\n")
        out = ''
        for input in inputs:
            output, error = capture_cpp_output_text(exe_path, input.split(" "))
            out += output
            if error:
                messagebox.showerror("Error", f"Runtime Error:\n{error}")
                return
        self.output_box.insert("1.0", out.strip())        


# ------------------ REORDER EDITOR WINDOW ------------------
class ReorderEditor:
    def __init__(self, parent: EditSetWindow | AssignmentUI):
        self.parent = parent
        self.isQuestion = isinstance(parent, EditSetWindow)
        self.data = parent.set_data["questions"] if self.isQuestion else parent.yaml_data["sets"]
        self.win = tk.Toplevel(parent.win if self.isQuestion else self.parent.root)
        self.win.geometry("400x400")
        self.win.title("Reorder")

        self.q_list = tk.Listbox(self.win)
        self.q_list.pack(fill="both", expand=True, padx=10, pady=10)

        btn_frame = ttk.Frame(self.win)
        btn_frame.pack(fill="x", padx=10, pady=5)
        ttk.Button(btn_frame, text="Move Up", command=self.move_up).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Move Down", command=self.move_down).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Close", command=self.win.destroy).pack(side="right", padx=5)

        self.refresh()

    def refresh(self):
        self.q_list.delete(0, "end")
        for q in self.data:
            val = q["text"] if self.isQuestion else q["name"]
            self.q_list.insert("end", val[:80])

    def move_up(self):
        idx = self.q_list.curselection()
        if idx and idx[0] > 0:
            i = idx[0]
            self.data[i], self.data[i - 1] = self.data[i - 1], self.data[i]
            self.refresh()
            self.q_list.select_set(i - 1)
            self.parent.refresh()
    
    def move_down(self):
        idx = self.q_list.curselection()
        if idx and idx[0] < len(self.data) - 1:
            i = idx[0]
            self.data[i], self.data[i + 1] = self.data[i + 1], self.data[i]
            self.refresh()
            self.q_list.select_set(i + 1)
            self.parent.refresh()
            

if __name__ == "__main__":
    root = tk.Tk()
    app = AssignmentUI(root)
    root.mainloop()
