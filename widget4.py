import tkinter as tk
from tkinter import messagebox, scrolledtext, font
import mss
from PIL import Image, ImageTk
import io
import base64
from openai import OpenAI
from datetime import datetime
import os

# ============================================================================
# ===================  PASTE YOUR API KEY HERE  ====================
# ============================================================================
# Replace "your-openrouter-api-key-goes-here" with your actual API key
OPENROUTER_API_KEY = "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"
# ============================================================================
# ============================================================================


# --- THEME COLORS (INSPIRED BY ANTIVIRUS UI) ---
BG_DARK = "#1e1e2f"         # Very dark blue/purple
BG_LIGHT = "#27293d"        # Lighter grey/blue
TEXT_COLOR = "#ecf0f1"      # Light grey/white
ACCENT_BLUE = "#3498db"     # Bright blue
ACCENT_BLUE_DARK = "#2980b9" # Darker blue
SUCCESS_COLOR = "#2ecc71"   # Green
WARN_COLOR = "#f39c12"      # Orange
ERROR_COLOR = "#e74c3c"     # Red


class ScamDetectionWidget:
    def __init__(self, root):
        self.root = root
        self.root.title("Real-Time Screen Shield")
        self.root.geometry("800x600") # Larger window
        self.root.configure(bg=BG_DARK)
        self.root.minsize(700, 500)
        
        self.client = None
        
        # 1. Load API key
        self.api_key = OPENROUTER_API_KEY
        
        # 2. Check key
        # *** IMPORTANT: I updated this check. If you use the placeholder, it will fail.
        if not self.api_key or self.api_key ==  self.api_key == "PASTE_YOUR_REAL_KEY_HERE":
            self.api_key_valid = False
        else:
            self.api_key_valid = True
            self.initialize_client()
            
        # 3. Load Fonts
        self.font_bold = font.Font(family="Arial", size=12, weight="bold")
        self.font_normal = font.Font(family="Arial", size=10)
        self.font_title = font.Font(family="Arial", size=18, weight="bold")
        
        # 4. Create UI
        self.create_ui()
            
        # 5. Initialize screenshot tool
        self.sct = mss.mss()

    def initialize_client(self):
        """Initializes the OpenRouter client with the current api_key."""
        if not self.api_key:
            print("API key not available to initialize client.")
            return
        try:
            self.client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=self.api_key,
            )
            print("OpenRouter client initialized successfully.")
        except Exception as e:
            messagebox.showerror("API Client Error", f"Failed to initialize client: {e}")
            self.client = None
    
    def create_ui(self):
        # --- Sidebar ---
        sidebar_frame = tk.Frame(self.root, bg=BG_LIGHT, width=200, relief=tk.RIDGE, borderwidth=1)
        sidebar_frame.pack(side=tk.LEFT, fill=tk.Y)
        
        logo_label = tk.Label(
            sidebar_frame, text="InfoClear", font=("Arial", 28, "bold"), 
            bg=BG_LIGHT, fg=ACCENT_BLUE
        )
        logo_label.pack(pady=20, padx=10)

        title_label = tk.Label(
            sidebar_frame, text="Screen Shield", font=("Arial", 16, "bold"),
            bg=BG_LIGHT, fg=TEXT_COLOR
        )
        title_label.pack(pady=(0, 20), padx=10)

        dashboard_btn = tk.Button(
            sidebar_frame, text="Dashboard", font=self.font_bold, bg=ACCENT_BLUE, fg=TEXT_COLOR,
            relief=tk.FLAT, activebackground=ACCENT_BLUE_DARK, activeforeground=TEXT_COLOR,
            anchor=tk.W, padx=20, pady=10
        )
        dashboard_btn.pack(fill=tk.X, pady=5, padx=15)
        
        settings_btn = tk.Button(
            sidebar_frame, text="Settings", font=self.font_bold, bg=BG_LIGHT, fg=TEXT_COLOR,
            relief=tk.FLAT, activebackground=BG_DARK, activeforeground=TEXT_COLOR,
            anchor=tk.W, padx=20, pady=10
        )
        settings_btn.pack(fill=tk.X, pady=5, padx=15)
        settings_btn.config(command=lambda: messagebox.showinfo("Info", "Settings panel not yet implemented."))

        # --- Main Frame ---
        main_frame = tk.Frame(self.root, bg=BG_DARK)
        main_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # --- Status Panel ---
        status_frame = tk.Frame(main_frame, bg=BG_LIGHT, relief=tk.RIDGE, borderwidth=1, padx=10, pady=10)
        status_frame.pack(pady=10, padx=20, fill=tk.X)
        
        status_title_label = tk.Label(
            status_frame, text="System Status:", font=self.font_bold,
            bg=BG_LIGHT, fg=TEXT_COLOR
        )
        status_title_label.pack(side=tk.LEFT)
        
        self.status_label = tk.Label(
            status_frame, text="Initializing...", font=self.font_bold,
            bg=BG_LIGHT, fg=WARN_COLOR
        )
        self.status_label.pack(side=tk.LEFT, padx=10)

        if self.api_key_valid:
            self.status_label.config(text="Protected", fg=SUCCESS_COLOR)
        else:
            self.status_label.config(text="API Key Missing", fg=ERROR_COLOR)
        
        # --- Scan Button Area (Will be hidden after scan) ---
        self.scan_frame = tk.Frame(main_frame, bg=BG_DARK)
        self.scan_frame.pack(pady=30, fill=tk.X, expand=True)

        self.scan_canvas = tk.Canvas(
            self.scan_frame, width=200, height=200, bg=BG_DARK,
            highlightthickness=0, cursor="hand2"
        )
        self.scan_canvas.pack()
        
        self.scan_oval = self.scan_canvas.create_oval(
            10, 10, 190, 190, outline=ACCENT_BLUE, width=4, fill=BG_LIGHT
        )
        self.scan_text = self.scan_canvas.create_text(
            100, 100, text="SCAN", font=("Arial", 30, "bold"), fill=ACCENT_BLUE
        )
        
        self.scan_canvas.bind("<Button-1>", self.on_scan_click)
        self.scan_canvas.bind("<Enter>", self.on_scan_hover)
        self.scan_canvas.bind("<Leave>", self.on_scan_leave)

        # --- Results Log (Will be hidden after scan) ---
        self.results_frame = tk.Frame(main_frame, bg=BG_DARK)
        self.results_frame.pack(pady=(10, 20), padx=20, fill=tk.BOTH, expand=True)
        
        results_label = tk.Label(
            self.results_frame, text="Scan Log (Full details saved to analysis_log.txt):", 
            font=self.font_bold, bg=BG_DARK, fg=TEXT_COLOR
        )
        results_label.pack(anchor=tk.W, pady=(0, 5))
        
        self.results_text = scrolledtext.ScrolledText(
            self.results_frame, wrap=tk.WORD, font=self.font_normal,
            bg=BG_LIGHT, fg=TEXT_COLOR, relief=tk.SUNKEN, borderwidth=2,
            insertbackground=TEXT_COLOR
        )
        self.results_text.pack(fill=tk.BOTH, expand=True)
        self.results_text.insert(tk.END, "Ready to scan. Click the 'SCAN' button to begin.\n")

        # --- Result Display Frame (Initially hidden) ---
        self.result_display_frame = tk.Frame(main_frame, bg=BG_DARK)
        # Note: This frame is NOT packed yet. It will be packed in analyze_image()

        self.result_icon_label = tk.Label(
            self.result_display_frame, text="", font=("Arial", 100, "bold"), bg=BG_DARK
        )
        self.result_icon_label.pack(pady=(50, 20)) # More padding on top

        self.result_text_label = tk.Label(
            self.result_display_frame, text="", font=self.font_bold, 
            bg=BG_DARK, wraplength=400 # Wraplength for nice text formatting
        )
        self.result_text_label.pack(pady=10, padx=20)
        
        self.reset_scan_button = tk.Button(
            self.result_display_frame, text="Scan Again", font=self.font_bold, 
            bg=ACCENT_BLUE, fg=TEXT_COLOR, relief=tk.FLAT, 
            activebackground=ACCENT_BLUE_DARK, activeforeground=TEXT_COLOR,
            command=self.reset_ui_to_scan # Command to reset the UI
        )
        self.reset_scan_button.pack(pady=30)

    def reset_ui_to_scan(self):
        """Hides the result UI and shows the main scan UI."""
        # Hide the result frame
        self.result_display_frame.pack_forget()
        
        # Show the scan and log frames again
        self.scan_frame.pack(pady=30, fill=tk.X, expand=True)
        self.results_frame.pack(pady=(10, 20), padx=20, fill=tk.BOTH, expand=True)
        
        # Re-enable the scan button
        self.scan_canvas.config(state=tk.NORMAL, cursor="hand2")
        
        # Reset the status label
        if self.api_key_valid:
            self.status_label.config(text="Protected", fg=SUCCESS_COLOR)
        else:
            self.status_label.config(text="API Key Missing", fg=ERROR_COLOR)

    # --- Canvas Button Events ---
    def on_scan_hover(self, event):
        if self.scan_canvas.cget('state') == tk.NORMAL:
            self.scan_canvas.itemconfig(self.scan_oval, fill=ACCENT_BLUE_DARK, outline=TEXT_COLOR)
            self.scan_canvas.itemconfig(self.scan_text, fill=TEXT_COLOR)
        
    def on_scan_leave(self, event):
        self.scan_canvas.itemconfig(self.scan_oval, fill=BG_LIGHT, outline=ACCENT_BLUE)
        self.scan_canvas.itemconfig(self.scan_text, fill=ACCENT_BLUE)

    def on_scan_click(self, event):
        if self.scan_canvas.cget('state') == tk.NORMAL:
            self.capture_and_analyze()

    # --- Core Functions (Capture Logic) ---
    def capture_screen(self):
        """Capture the entire screen"""
        try:
            self.root.iconify()
            self.root.after(500, self._capture_after_delay)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to minimize window: {str(e)}")
            self.root.deiconify()
            # Re-enable scan button on error
            self.scan_canvas.config(state=tk.NORMAL, cursor="hand2")
            return None

    def _capture_after_delay(self):
        """Internal function to capture after a delay"""
        try:
            monitor = self.sct.monitors[1]
            screenshot = self.sct.grab(monitor)
            self.root.deiconify()
            
            img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
            
            # Start the analysis
            self.analyze_image(img)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to capture screen: {str(e)}")
            self.root.deiconify()
            self.status_label.config(text="Capture Failed", fg=ERROR_COLOR)
            # Re-enable scan button on error
            self.scan_canvas.config(state=tk.NORMAL, cursor="hand2")

    
    def image_to_base64(self, image):
        """Convert PIL Image to base64 string"""
        buffered = io.BytesIO()
        image.save(buffered, format="PNG")
        img_bytes = buffered.getvalue()
        img_base64 = base64.b64encode(img_bytes).decode('utf-8')
        return img_base64
    
    def analyze_with_openai(self, image_base64):
        """Send image to OpenRouter API for analysis"""
        if not self.client:
            raise ValueError("OpenRouter client is not initialized. Check your API key in the script.")
        
        try:
            response = self.client.chat.completions.create(
                extra_headers={
                    "HTTP-Referer": "https://github.com/scam-detection-widget", # Optional
                    "X-Title": "Scam Detection Widget", # Optional
                },
                model="openai/gpt-4o", 
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an AI assistant with two primary roles: a **Cybersecurity Expert** and a **Fact-Checking Specialist**.\n"
                            "Your job is to analyze the provided screenshot.\n\n"
                            "1.  **Cybersecurity Scan:** First, look for signs of technical scams. This includes fake virus alerts, phishing attempts (fake login pages), urgent threats, requests for personal info/passwords, or suspicious pop-ups.\n\n"
                            "2.  **Fact-Check & Misinformation Scan:** Second, read the text on the screen and critically evaluate its claims. Check for sensationalized language, unverifiable 'facts', claims that contradict well-established scientific or historical consensus, or content designed to mislead (disinformation).\n\n"
                            "3.  **Balanced Judgment:** Weigh both threats. A legitimate news site (no security risk) might still spread misinformation. A site might be a scam *and* contain misinformation. Clearly distinguish between these."
                        )
                    },
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    "Analyze this screenshot based on your two roles (Cybersecurity and Fact-Checking). Provide:\n"
                                    "1.  **Overall Assessment:** **SCAM**, **MISINFORMATION**, **POTENTIAL RISK**, or **LEGITIMATE**.\n"
                                    "2.  **Confidence:** (High/Medium/Low)\n"
                                    "3.  **Cybersecurity Analysis:** (e.g., 'No phishing threats detected.')\n"
                                    "4.  **Fact-Check Analysis:** (e.g., 'The claims in this article are unsubstantiated and contradict expert consensus.')\n"
                                    "5.  **Recommendation:** (e.g., 'This site appears safe, but its information should be cross-referenced with reliable sources.')"
                                )
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{image_base64}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=500
            )
            
            return response.choices[0].message.content
        except Exception as e:
            raise Exception(f"OpenRouter API error: {str(e)}")

    def analyze_image(self, image):
        """Handles image analysis, backend logging, and UI updates."""
        try:
            # Update status to Analyzing
            self.status_label.config(text="Analyzing...", fg=WARN_COLOR)
            self.root.update_idletasks() # Refresh UI
            
            # Convert to base64
            image_base64 = self.image_to_base64(image)
            
            # Analyze with OpenRouter
            analysis = self.analyze_with_openai(image_base64)
            
            # --- Backend Log ---
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_entry = f"\n{'='*60}\n"
            log_entry += f"Scan Time: {timestamp}\n"
            log_entry += f"{'='*60}\n\n"
            log_entry += analysis
            log_entry += f"\n\n{'='*60}\n\n"
            
            # Write to backend log file
            try:
                with open("analysis_log.txt", "a", encoding="utf-8") as f:
                    f.write(log_entry)
                # Also add a summary to the UI log
                self.results_text.insert(tk.END, f"[{timestamp}] Analysis complete. See 'analysis_log.txt' for details.\n")
                self.results_text.see(tk.END)
            except Exception as e:
                print(f"Failed to write to log file: {e}") # Non-critical, just print

            # --- Parse the result ---
            analysis_upper = analysis.upper()
            result_icon = ""
            result_color = ""
            result_message = ""

            # ================================================================
            # ===           MODIFIED PARSING LOGIC STARTS HERE           ===
            # ================================================================
            # We now look for the full label and the result, which is more robust
            
            if "**OVERALL ASSESSMENT:** SCAM" in analysis_upper:
                result_icon = "✕" # Red Cross
                result_color = ERROR_COLOR
                result_message = "Threat Detected: This content appears to be a scam. Do not trust this site or enter any personal information."
            
            elif ("**OVERALL ASSESSMENT:** MISINFORMATION" in analysis_upper or 
                  "**OVERALL ASSESSMENT:** POTENTIAL RISK" in analysis_upper):
                result_icon = "⚠️" # Warning
                result_color = WARN_COLOR
                result_message = "Warning: This content may contain misinformation. Please be careful and verify information with other sources."
            
            elif "**OVERALL ASSESSMENT:** LEGITIMATE" in analysis_upper:
                result_icon = "✓" # Green Tick
                result_color = SUCCESS_COLOR
                result_message = "This content appears to be legitimate and trustable."
            
            else:
                # Fallback if AI response doesn't match expected format
                result_icon = "?"
                result_color = TEXT_COLOR
                result_message = "Analysis complete, but the result was inconclusive. Please review the `analysis_log.txt` file for details."
                # This print statement will help debug if it fails again
                print(f"DEBUG: Could not parse AI response. Response (upper): {analysis_upper}")
            
            # ================================================================
            # ===            MODIFIED PARSING LOGIC ENDS HERE            ===
            # ================================================================

            # --- Update UI ---
            # 1. Hide the scan and log frames
            self.scan_frame.pack_forget()
            self.results_frame.pack_forget()
            
            # 2. Configure and show the result frame
            self.result_icon_label.config(text=result_icon, fg=result_color)
            self.result_text_label.config(text=result_message, fg=result_color)
            self.result_display_frame.pack(fill=tk.BOTH, expand=True)

            # 3. Update main status bar
            self.status_label.config(text="Scan Complete", fg=result_color)
            
        except Exception as e:
            self.status_label.config(text="Analysis Error", fg=ERROR_COLOR)
            messagebox.showerror("Error", f"Failed to analyze screen: {str(e)}")
            # Re-enable scan button on error
            self.scan_canvas.config(state=tk.NORMAL, cursor="hand2")
    
    def capture_and_analyze(self):
        """Main function to capture screen and analyze"""
        # 1. Check for API key
        if not self.client:
            messagebox.showwarning(
                "API Key Required",
                "Your OpenRouter API key is missing or incorrect. Please edit the python script and add your key to the `OPENROUTER_API_KEY` variable at the top."
            )
            self.status_label.config(text="API Key Missing", fg=ERROR_COLOR)
            return
        
        # 2. Disable scan button to prevent multi-clicks
        self.scan_canvas.config(state=tk.DISABLED, cursor="")

        # 3. Try to capture screen
        try:
            self.status_label.config(text="Capturing...", fg=ACCENT_BLUE)
            self.root.update_idletasks() # Refresh UI
            
            # This will minimize, wait, capture, and then call analyze_image
            self.capture_screen() 
            
        except Exception as e:
            self.status_label.config(text="Capture Error", fg=ERROR_COLOR)
            messagebox.showerror("Error", f"An unexpected error occurred: {str(e)}")
            # Re-enable scan button on error
            self.scan_canvas.config(state=tk.NORMAL, cursor="hand2")


def main():
    # --- Check for required libraries ---
    try:
        import mss
        from PIL import Image, ImageTk
        from openai import OpenAI
    except ImportError as e:
        print(f"Missing required library: {e.name}")
        print("Please install the required libraries by running:")
        print("pip install mss pillow openai")
        return

    root = tk.Tk()
    app = ScamDetectionWidget(root)
    root.mainloop()


if __name__ == "__main__":
    main()