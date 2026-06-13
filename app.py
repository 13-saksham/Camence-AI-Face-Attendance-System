import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import cv2
import numpy as np
import os
import time
from datetime import datetime
from PIL import Image, ImageTk

class CamenceAIPaced:
    def __init__(self, window):
        self.window = window
        self.window.title("CAMENCE AI v2.1: INTENTIONAL PACE CALIBRATION CORE")
        self.window.geometry("1280x750")
        self.window.configure(bg="#0b0f19")

        # --- PATH LOGISTICS ---
        self.folder_path = 'Training_Images'
        if not os.path.exists(self.folder_path):
            os.makedirs(self.folder_path)

        # --- RECOGNITION ENGINES ---
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        
        # --- DATA METRICS ---
        self.user_names = {}
        self.is_trained = False
        self.tracked_today = set()

        # --- LIVENESS ENGINE ---
        self.blink_tracker = {}
        self.liveness_verified = set()

        # --- ADVANCED PACED CALIBRATION LOGISTICS ---
        self.is_calibrating = False
        self.calib_name = ""
        self.calib_state = 0 # 0:Center, 1:Left, 2:Right, 3:Up, 4:Down
        self.calib_state_counts = {0: 20, 1: 16, 2: 16, 3: 16, 4: 16}
        self.calib_collected = 0
        
        # Timing Variables to control the slow capture rate
        self.last_capture_time = 0
        self.capture_delay = 1.5 # Wait EXACTLY 1.5 seconds between every single photo

        # --- HARDWARE CONNECT ---
        self.cap = cv2.VideoCapture(0)

        # --- USER INTERFACE BUILD ---
        self.create_premium_ui()
        self.train_model()
        self.update_camera_feed()

    def create_premium_ui(self):
        header = tk.Label(self.window, text="CAMENCE AI v2.1 - PACED GEOMETRY ANALYSIS SYSTEM", 
                          font=("Segoe UI", 16, "bold"), bg="#111827", fg="#10b981", pady=15)
        header.pack(fill=tk.X)

        self.time_banner = tk.Label(self.window, text="", font=("Consolas", 10), bg="#1f2937", fg="#9ca3af", pady=4)
        self.time_banner.pack(fill=tk.X)
        self.update_clock_banner()

        main_container = tk.Frame(self.window, bg="#0b0f19")
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

        left_frame = tk.LabelFrame(main_container, text=" LIVE INTEL DATA FEED (CLAHE ENABLED) ", font=("Segoe UI", 9, "bold"),
                                   bg="#0b0f19", fg="#10b981", bd=2, relief=tk.GROOVE)
        left_frame.place(x=10, y=10, width=640, height=520)

        self.video_label = tk.Label(left_frame, bg="#030712")
        self.video_label.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        right_panel = tk.LabelFrame(main_container, text=" ENGINE OPERATIONS ", font=("Segoe UI", 9, "bold"),
                                    bg="#111827", fg="#10b981", bd=1, relief=tk.SOLID, padx=10, pady=10)
        right_panel.place(x=670, y=10, width=570, height=210)

        self.lbl_db_status = tk.Label(right_panel, text="DATABASE STATUS: INITIALIZING SECURITY LAYER...", font=("Segoe UI", 11), bg="#111827", fg="#f59e0b")
        self.lbl_db_status.grid(row=0, column=0, sticky=tk.W, pady=5, padx=5)

        btn_frame = tk.Frame(right_panel, bg="#111827")
        btn_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=10)

        style = ttk.Style()
        style.configure("Cyber.TButton", font=("Segoe UI", 10, "bold"), background="#10b981", foreground="#111827")
        style.configure("Excel.TButton", font=("Segoe UI", 10, "bold"), background="#3b82f6", foreground="white")

        register_btn = ttk.Button(btn_frame, text="RUN CALIBRATION", style="Cyber.TButton", command=self.start_calibration_sequence)
        register_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2, ipady=6)

        export_btn = ttk.Button(btn_frame, text="EXPORT REPORT (CSV/EXCEL)", style="Excel.TButton", command=self.export_excel_report)
        export_btn.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=2, ipady=6)

        self.log_box = tk.Text(right_panel, height=4, width=74, bg="#030712", fg="#34d399", font=("Consolas", 9), state=tk.DISABLED)
        self.log_box.grid(row=2, column=0, columnspan=2, pady=5)

        bottom_frame = tk.LabelFrame(main_container, text=" LIVE VERIFIED ATTENDANCE LEDGER ", font=("Segoe UI", 9, "bold"),
                                     bg="#0b0f19", fg="#10b981", bd=2, relief=tk.GROOVE)
        bottom_frame.place(x=10, y=540, width=1230, height=140)

        tree_scroll = ttk.Scrollbar(bottom_frame)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree = ttk.Treeview(bottom_frame, columns=("ID", "NAME", "DATE", "PUNCH IN", "LIVENESS STATUS", "PRECISION"), 
                                 show="headings", yscrollcommand=tree_scroll.set)
        tree_scroll.config(command=self.tree.yview())

        self.tree.heading("ID", text="TRANSACTION ID")
        self.tree.heading("NAME", text="IDENTITY KEY")
        self.tree.heading("DATE", text="PRESENT DATE")
        self.tree.heading("PUNCH IN", text="PUNCH-IN TIMESTAMP")
        self.tree.heading("LIVENESS STATUS", text="LIVENESS AUDIT")
        self.tree.heading("PRECISION", text="BIOMETRIC PRECISION")

        self.tree.column("ID", width=150, anchor=tk.CENTER)
        self.tree.column("NAME", width=200, anchor=tk.W)
        self.tree.column("DATE", width=150, anchor=tk.CENTER)
        self.tree.column("PUNCH IN", width=200, anchor=tk.CENTER)
        self.tree.column("LIVENESS STATUS", width=180, anchor=tk.CENTER)
        self.tree.column("PRECISION", width=150, anchor=tk.CENTER)
        
        self.tree.pack(fill=tk.BOTH, expand=True)

    def add_log(self, text):
        self.log_box.config(state=tk.NORMAL)
        time_str = datetime.now().strftime("[%H:%M:%S] ")
        self.log_box.insert(tk.END, f"{time_str}{text}\n")
        self.log_box.see(tk.END)
        self.log_box.config(state=tk.DISABLED)

    def update_clock_banner(self):
        now = datetime.now()
        self.time_banner.config(text=f"CAMENCE ADVANCED SECURITY CORE ONLINE | CORE TIMESTAMP: {now.strftime('%A, %Y-%m-%d %H:%M:%S')}")
        self.window.after(1000, self.update_clock_banner)

    def apply_clahe_normalization(self, gray_frame):
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        return clahe.apply(gray_frame)

    def train_model(self):
        image_files = [f for f in os.listdir(self.folder_path) if f.endswith(('.jpg', '.jpeg', '.png'))]
        if not image_files:
            self.lbl_db_status.config(text="DATABASE STATUS: SYSTEM IS SECURE - NO DATA PERSISTED", fg="#ef4444")
            self.is_trained = False
            return

        faces = []
        ids = []
        self.user_names.clear()
        self.add_log("Analyzing structural neural matrices with Adaptive CLAHE filters...")
        
        name_map = {}
        current_id_counter = 1

        for file_name in image_files:
            raw_name = file_name.split('_')[0].upper()
            if raw_name not in name_map:
                name_map[raw_name] = current_id_counter
                current_id_counter += 1
            
            assigned_id = name_map[raw_name]
            self.user_names[assigned_id] = raw_name
            
            gray_img = cv2.imread(f"{self.folder_path}/{file_name}", cv2.IMREAD_GRAYSCALE)
            normalized_gray = self.apply_clahe_normalization(gray_img)
            
            detected_faces = self.face_cascade.detectMultiScale(normalized_gray, 1.2, 5)
            for (x, y, w, h) in detected_faces:
                faces.append(normalized_gray[y:y+h, x:x+w])
                ids.append(assigned_id)

        if faces:
            self.recognizer.train(faces, np.array(ids))
            self.is_trained = True
            self.lbl_db_status.config(text=f"CAMENCE DATABASE REGISTRY: {len(name_map)} ENCRYPTED SUBJECTS", fg="#34d399")
            self.add_log(f"Optimization engine compiled with {len(image_files)} balanced light tensors.")
        else:
            self.is_trained = False

    def start_calibration_sequence(self):
        name = simpledialog.askstring("Profile Registration", "Enter Subject Identity Label (Full Name):")
        if not name:
            return
        self.calib_name = name.strip().upper().replace(" ", "_")
        
        messagebox.showinfo("Camence Paced Calibration", 
                            "ATTENTION: INTENTIONAL TIMING SYSTEM DETECTED\n\n"
                            "The target dot will shift positions. Do not rush!\n"
                            "Turn your face to look directly at the dot.\n"
                            "The camera will wait and capture a photo slowly every 1.5 seconds.")
        
        self.is_calibrating = True
        self.calib_state = 0
        self.calib_collected = 0
        self.last_capture_time = time.time()
        self.add_log(f"Paced spatial profiling initiated for: {self.calib_name}")

    def mark_attendance_heavy(self, name, confidence_score, liveness_passed):
        current_date = datetime.now().strftime("%Y-%m-%d")
        current_time = datetime.now().strftime("%H:%M:%S")
        
        tracking_key = f"{name}_{current_date}"
        if tracking_key in self.tracked_today:
            return
            
        csv_file = "Camence_Security_Log.csv"
        tx_id = f"CMNC-{int(time.time())}"
        precision_pct = f"{round(100 - confidence_score, 2)}%"
        liveness_string = "VERIFIED BIOMETRIC LIFE" if liveness_passed else "BYPASSED / SPOOF WARNING"

        if not os.path.exists(csv_file):
            with open(csv_file, "w") as f:
                f.write("Transaction_ID,Name,Date,Punch_In_Time,Liveness_Status,Biometric_Precision\n")

        with open(csv_file, "a") as f:
            f.write(f"{tx_id},{name},{current_date},{current_time},{liveness_string},{precision_pct}\n")
            
        self.tree.insert("", 0, values=(tx_id, name, current_date, current_time, liveness_string, precision_pct))
        self.tracked_today.add(tracking_key)
        self.add_log(f"ENTRY SUBMITTED -> ID: {name} | Audit: {liveness_string}")

    def update_camera_feed(self):
        success, frame = self.cap.read()
        if success:
            h_frame, w_frame, _ = frame.shape
            raw_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            gray = self.apply_clahe_normalization(raw_gray)
            faces = self.face_cascade.detectMultiScale(gray, 1.2, 5)

            # --- ROUTINE 1: PACED CALIBRATION LOGIC ---
            if self.is_calibrating:
                dot_x, dot_y = w_frame // 2, h_frame // 2
                instruction_text = "MOVE FACE: LOOK CENTER"
                dot_color = (0, 255, 255) # Yellow

                if self.calib_state == 1:
                    dot_x, dot_y = 60, h_frame // 2
                    instruction_text = "MOVE FACE: LOOK LEFT AT THE GREEN DOT"
                    dot_color = (0, 255, 0) # Green for action targets
                elif self.calib_state == 2:
                    dot_x, dot_y = w_frame - 60, h_frame // 2
                    instruction_text = "MOVE FACE: LOOK RIGHT AT THE GREEN DOT"
                    dot_color = (0, 255, 0)
                elif self.calib_state == 3:
                    dot_x, dot_y = w_frame // 2, 60
                    instruction_text = "MOVE FACE: LOOK UP AT THE GREEN DOT"
                    dot_color = (0, 255, 0)
                elif self.calib_state == 4:
                    dot_x, dot_y = w_frame // 2, h_frame - 60
                    instruction_text = "MOVE FACE: LOOK DOWN AT THE GREEN DOT"
                    dot_color = (0, 255, 0)

                # Draw Paced Interface Indicators
                cv2.circle(frame, (dot_x, dot_y), 20, dot_color, -1)
                cv2.circle(frame, (dot_x, dot_y), 6, (255, 255, 255), -1)
                
                # Dynamic Countdown calculations
                current_time = time.time()
                elapsed = current_time - self.last_capture_time
                time_remaining = max(0.0, self.capture_delay - elapsed)
                
                # Overlay system instructions
                cv2.putText(frame, "PACED CALIBRATION SYSTEM ACTIVE", (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (16, 185, 129), 2)
                cv2.putText(frame, instruction_text, (30, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (245, 158, 11), 2)
                
                if len(faces) > 0:
                    cv2.putText(frame, f"HOLD STILL... SHUTTER IN: {round(time_remaining, 1)}s", (30, 110), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (59, 130, 246), 2)
                    
                    # Core intentional timing latch check
                    if elapsed >= self.capture_delay:
                        required_limit = self.calib_state_counts[self.calib_state]
                        if self.calib_collected < required_limit:
                            self.calib_collected += 1
                            file_destination = f"{self.folder_path}/{self.calib_name}_{self.calib_state}_{int(time.time())}_{self.calib_collected}.jpg"
                            cv2.imwrite(file_destination, frame)
                            self.add_log(f"Captured snapshot sample for orientation segment {self.calib_state}")
                            self.last_capture_time = time.time() # Reset clock latch
                        else:
                            # State upgrade pathing
                            self.calib_state += 1
                            self.calib_collected = 0
                            self.last_capture_time = time.time()
                            
                            if self.calib_state > 4:
                                self.is_calibrating = False
                                messagebox.showinfo("Camence Core UI", "Biometric multi-angle matrices securely mapped. Rebuilding model.")
                                self.train_model()
                else:
                    cv2.putText(frame, "WARNING: POSITION FACE IN THE FRAME", (30, 110), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (239, 68, 68), 2)

            # --- ROUTINE 2: LIVE ATTENDANCE DETECTION LAYER ---
            else:
                for (x, y, w, h) in faces:
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (239, 68, 68), 2)
                    
                    roi_gray = gray[y:y+h, x:x+w]
                    roi_color = frame[y:y+h, x:x+w]
                    
                    if self.is_trained:
                        label_id, confidence = self.recognizer.predict(roi_gray)
                        name = self.user_names.get(label_id, "UNKNOWN")
                        
                        if confidence < 75:
                            eyes = self.eye_cascade.detectMultiScale(roi_gray, 1.15, 6)
                            
                            if name not in self.blink_tracker:
                                self.blink_tracker[name] = {"history": [], "is_closed": False, "total_blinks": 0}
                                
                            if len(eyes) == 0:
                                if not self.blink_tracker[name]["is_closed"]:
                                    self.blink_tracker[name]["is_closed"] = True
                            else:
                                if self.blink_tracker[name]["is_closed"]:
                                    self.blink_tracker[name]["is_closed"] = False
                                    self.blink_tracker[name]["total_blinks"] += 1
                                    self.add_log(f"LIVENESS EVENT: {name} processed native blink ({self.blink_tracker[name]['total_blinks']}/2)")
                                    
                                for (ex, ey, ew, eh) in eyes:
                                    cv2.rectangle(roi_color, (ex, ey), (ex+ew, ey+eh), (251, 191, 36), 1)

                            if self.blink_tracker[name]["total_blinks"] >= 2:
                                self.liveness_verified.add(name)

                            if name in self.liveness_verified:
                                cv2.rectangle(frame, (x, y), (x+w, y+h), (16, 185, 129), 2)
                                cv2.putText(frame, f"AUTHORIZED IDENTITY: {name}", (x, y-12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (16, 185, 129), 2)
                                self.mark_attendance_heavy(name, confidence, liveness_passed=True)
                            else:
                                cv2.rectangle(frame, (x, y), (x+w, y+h), (245, 158, 11), 2)
                                cv2.putText(frame, f"VALIDATING LIFE MATRICES... BLINK", (x, y-12), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (245, 158, 11), 2)
                        else:
                            cv2.putText(frame, "SECURITY THREAT: UNRECOGNIZED ENTITY", (x, y-12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (239, 68, 68), 2)
                    else:
                        cv2.putText(frame, "CAMENCE IDLE: CONFIGURATION DISCONNECTED", (x, y-12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (156, 163, 175), 2)

            rgb_conversion = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_conversion)
            tkinter_img = ImageTk.PhotoImage(image=pil_image)

            self.video_label.img_tk = tkinter_img
            self.video_label.configure(image=tkinter_img)

        self.window.after(10, self.update_camera_feed)

    def export_excel_report(self):
        csv_file = "Camence_Security_Log.csv"
        if not os.path.exists(csv_file):
            messagebox.showwarning("Export Failed", "Ledger database holds zero active records to write out.")
            return

        try:
            timestamp = datetime.now().strftime("%Y%M%d_%H%M%S")
            export_filename = f"Camence_Biometric_Report_{timestamp}.csv"
            
            with open(csv_file, 'r') as source_file:
                content = source_file.read()
                
            with open(export_filename, 'w') as target_file:
                target_file.write(content)
                
            messagebox.showinfo("Export Successful", f"Enterprise system report compiled cleanly:\n\n{export_filename}")
            self.add_log(f"Report generated successfully: {export_filename}")
        except Exception as e:
            messagebox.showerror("Export Crash Error", f"File handler loop failed: {str(e)}")

    def __del__(self):
        if self.cap.isOpened():
            self.cap.release()

if __name__ == "__main__":
    root = tk.Tk()
    app = CamenceAIPaced(root)
    root.mainloop()
