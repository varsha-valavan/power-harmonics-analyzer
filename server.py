import numpy as np
import tkinter as tk
from tkinter import ttk, scrolledtext, LabelFrame
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading
import json

# Server IP and Port Configuration
SERVER_IP = "0.0.0.0"  # Listen on all available network interfaces
SERVER_PORT = 8080     # Choose an available port

# Placeholder for data received from ESP32
voltage_data = None
current_data = None

# HTTP Request Handler
class ESP32DataHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        global voltage_data, current_data
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            # Parse received JSON data
            data = json.loads(post_data.decode('utf-8'))
            voltage_data = np.array(data['voltage'])
            current_data = np.array(data['current'])
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Data received")
        except (json.JSONDecodeError, KeyError) as e:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Invalid data format")

def start_server():
    print(f"Server is running at http://{SERVER_IP}:{SERVER_PORT}")
    server = HTTPServer((SERVER_IP, SERVER_PORT), ESP32DataHandler)
    server.serve_forever()

# Start server thread
server_thread = threading.Thread(target=start_server, daemon=True)
server_thread.start()

# Perform FFT and calculate harmonic magnitudes
def analyze_fft(signal):
    fft_values = np.fft.fft(signal)
    fft_magnitudes = np.abs(fft_values)
    return fft_magnitudes[:len(fft_magnitudes) // 2]

# Detect issues based on harmonic patterns
def detect_issues(harmonics, threshold=0.05):
    issues = []
    fundamental = harmonics[1]

    # High Harmonic Content in Current
    total_harmonic_content = np.sum(harmonics[2:]) / fundamental
    if total_harmonic_content > threshold * 5:
        issues.append(("High Harmonic Content", "core saturation or non-linear load characteristics", range(2, len(harmonics)), 'red'))
    
    # Odd Harmonic Dominance
    odd_harmonics = [harmonics[i] for i in range(3, len(harmonics), 2)]
    odd_harmonic_content = sum(odd_harmonics) / fundamental
    if odd_harmonic_content > threshold:
        issues.append(("Odd Harmonic Dominance", "magnetic core properties and saturation effects", range(3, len(harmonics), 2), 'blue'))

    # Even Harmonic Dominance
    even_harmonics = [harmonics[i] for i in range(2, len(harmonics), 2)]
    even_harmonic_content = sum(even_harmonics) / fundamental
    if even_harmonic_content > threshold:
        issues.append(("Even Harmonics", "unbalanced or asymmetrical operation", range(2, len(harmonics), 2), 'green'))

    # Asymmetry in Harmonics
    asymmetry_ratio = abs(odd_harmonic_content - even_harmonic_content)
    if asymmetry_ratio > threshold:
        issues.append(("Asymmetry in Waveforms", "core saturation or unbalanced loads", range(2, len(harmonics)), 'purple'))
    
    if not issues:
        issues.append(("No significant issues detected", "", None, None))

    return issues

# Plot time-domain and frequency-domain harmonics with highlighted issues
def plot_waveforms_and_harmonics(canvas, frequencies, voltage_data, current_data, voltage_fft, current_fft, voltage_issues, current_issues):
    fig, (ax1, ax2, ax3, ax4) = plt.subplots(4, 1, figsize=(8, 10), dpi=100)
    
    # Plot Voltage Time-domain waveform
    ax1.plot(voltage_data, label="Voltage Waveform")
    ax1.set_title("Voltage Time-Domain Waveform")
    ax1.set_xlabel("Samples")
    ax1.set_ylabel("Voltage (V)")
    ax1.grid(True)
    
    # Plot Current Time-domain waveform
    ax2.plot(current_data, label="Current Waveform", color='orange')
    ax2.set_title("Current Time-Domain Waveform")
    ax2.set_xlabel("Samples")
    ax2.set_ylabel("Current (A)")
    ax2.grid(True)

    # Plot Voltage Harmonics
    ax3.plot(frequencies, voltage_fft, label="Voltage Harmonics")
    ax3.set_title("Voltage Harmonics")
    ax3.set_xlabel("Frequency (Hz)")
    ax3.set_ylabel("Magnitude")
    ax3.grid(True)
    
    # Highlight voltage issues with color coding
    for issue in voltage_issues:
        if issue[2]:  # Check if there are specific indices to highlight
            ax3.scatter(frequencies[list(issue[2])], voltage_fft[list(issue[2])], color=issue[3], label=issue[0])
    
    # Plot Current Harmonics
    ax4.plot(frequencies, current_fft, label="Current Harmonics", color='orange')
    ax4.set_title("Current Harmonics")
    ax4.set_xlabel("Frequency (Hz)")
    ax4.set_ylabel("Magnitude")
    ax4.grid(True)
    
    # Highlight current issues with color coding
    for issue in current_issues:
        if issue[2]:  # Check if there are specific indices to highlight
            ax4.scatter(frequencies[list(issue[2])], current_fft[list(issue[2])], color=issue[3], label=issue[0])

    fig.tight_layout()
    canvas.figure = fig
    canvas.draw()

# Main function to analyze data and display results
def analyze_data():
    global voltage_data, current_data
    
    if voltage_data is None or current_data is None:
        issue_display.config(state='normal')
        issue_display.delete(1.0, tk.END)
        issue_display.insert(tk.END, "No data received from ESP32. Please check your connection.\n")
        issue_display.config(state='disabled')
        return

    voltage_fft = analyze_fft(voltage_data)
    current_fft = analyze_fft(current_data)

    # Detect issues
    voltage_issues = detect_issues(voltage_fft)
    current_issues = detect_issues(current_fft)

    # Update UI with detected issues
    issue_display.config(state='normal')
    issue_display.delete(1.0, tk.END)
    issue_display.insert(tk.END, "Voltage Harmonics Analysis:\n")
    for issue in voltage_issues:
        issue_display.insert(tk.END, f"- {issue[0]}: {issue[1]}\n")
    issue_display.insert(tk.END, "\nCurrent Harmonics Analysis:\n")
    for issue in current_issues:
        issue_display.insert(tk.END, f"- {issue[0]}: {issue[1]}\n")
    issue_display.config(state='disabled')

    # Define frequency range and plot waveforms and harmonics with highlighted issues
    frequencies = np.fft.fftfreq(len(voltage_data), 1 / 512)[:len(voltage_fft)]
    plot_waveforms_and_harmonics(canvas, frequencies, voltage_data, current_data, voltage_fft, current_fft, voltage_issues, current_issues)

# Set up the main UI window
root = tk.Tk()
root.title("Transformer Harmonic Analysis")
root.geometry("1200x800")

# Display server address and port
server_info = f"Server Address: {SERVER_IP}\nPort: {SERVER_PORT}"
server_info_label = ttk.Label(root, text=server_info, foreground="black")
server_info_label.place(relx=0.0, rely=0.0, anchor="nw")

# Frame for the left panel (issue display and legend)
left_frame = ttk.Frame(root, padding="10")
left_frame.grid(row=0, column=0, sticky="NSEW", padx=(10, 0))

# Scrollable text box to display issues
issue_display = scrolledtext.ScrolledText(left_frame, width=20, height=25, wrap=tk.WORD, state='disabled')
issue_display.grid(row=0, column=0, sticky="NSEW")

# Color code legend at the bottom left
legend_frame = LabelFrame(left_frame, text="Issue Color Codes", padx=10, pady=5)
legend_frame.grid(row=1, column=0, pady=10, sticky="S")
tk.Label(legend_frame, text="High Harmonic Content", fg="red").pack(anchor="w")
tk.Label(legend_frame, text="Odd Harmonic Dominance", fg="blue").pack(anchor="w")
tk.Label(legend_frame, text="Even Harmonics", fg="green").pack(anchor="w")
tk.Label(legend_frame, text="Asymmetry in Waveforms", fg="purple").pack(anchor="w")

# Frame for the harmonics plot on the right
plot_frame = ttk.Frame(root, padding="10")
plot_frame.grid(row=0, column=1, sticky="NSEW")

# Set up the Matplotlib canvas in the plot frame
canvas = FigureCanvasTkAgg(plt.Figure(figsize=(8, 6)), master=plot_frame)
canvas.get_tk_widget().grid(row=0, column=0, sticky="NSEW")

# Button to start analysis
analyze_button = ttk.Button(left_frame, text="Analyze Harmonics", command=analyze_data)
analyze_button.grid(row=2, column=0, pady=5, sticky="S")

# Configure grid weights
root.columnconfigure(1, weight=1)
root.rowconfigure(0, weight=1)
left_frame.rowconfigure(0, weight=1)
plot_frame.columnconfigure(0, weight=1)
plot_frame.rowconfigure(0, weight=1)

# Start the GUI loop
root.mainloop()