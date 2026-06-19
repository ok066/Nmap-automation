import subprocess
import tkinter as tk
from tkinter import scrolledtext, messagebox, filedialog, ttk
from datetime import datetime
import threading
import csv
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import json

# Global flag to stop scanning
stop_scan = False

# Config file for email settings
CONFIG_FILE = "scanner_config.json"

def load_config():
    """Load saved email configuration"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_config(config):
    """Save email configuration"""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=4)

def send_email_report(summaries):
    """Send scan report via email"""
    if not summaries:
        messagebox.showwarning("Warning", "No scan data to send")
        return False
    
    # Get email settings from user
    email_window = tk.Toplevel()
    email_window.title("Email Report Settings")
    email_window.geometry("500x550")
    email_window.resizable(False, False)
    
    # Load saved config
    saved_config = load_config()
    
    tk.Label(email_window, text="Send Scan Report via Email", font=("Arial", 14, "bold")).pack(pady=10)
    
    # Email fields frame
    frame = tk.Frame(email_window)
    frame.pack(pady=10, padx=20, fill=tk.BOTH)
    
    # SMTP Server
    tk.Label(frame, text="SMTP Server:", anchor="w").grid(row=0, column=0, sticky="w", pady=5)
    smtp_entry = tk.Entry(frame, width=40)
    smtp_entry.grid(row=0, column=1, pady=5, padx=5)
    smtp_entry.insert(0, saved_config.get("smtp_server", "smtp.gmail.com"))
    
    tk.Label(frame, text="SMTP Port:", anchor="w").grid(row=1, column=0, sticky="w", pady=5)
    port_entry = tk.Entry(frame, width=40)
    port_entry.grid(row=1, column=1, pady=5, padx=5)
    port_entry.insert(0, saved_config.get("smtp_port", "587"))
    
    # Sender Email
    tk.Label(frame, text="Your Email:", anchor="w").grid(row=2, column=0, sticky="w", pady=5)
    sender_entry = tk.Entry(frame, width=40)
    sender_entry.grid(row=2, column=1, pady=5, padx=5)
    sender_entry.insert(0, saved_config.get("sender_email", ""))
    
    # Password
    tk.Label(frame, text="App Password:", anchor="w").grid(row=3, column=0, sticky="w", pady=5)
    password_entry = tk.Entry(frame, width=40, show="*")
    password_entry.grid(row=3, column=1, pady=5, padx=5)
    if saved_config.get("password"):
        password_entry.insert(0, saved_config.get("password"))
    
    # Recipient Email
    tk.Label(frame, text="Recipient Email:", anchor="w").grid(row=4, column=0, sticky="w", pady=5)
    recipient_entry = tk.Entry(frame, width=40)
    recipient_entry.grid(row=4, column=1, pady=5, padx=5)
    recipient_entry.insert(0, saved_config.get("recipient_email", ""))
    
    # Separator
    ttk.Separator(frame, orient='horizontal').grid(row=5, column=0, columnspan=2, sticky="ew", pady=10)
    
    # Email options
    tk.Label(frame, text="Email Subject:", anchor="w").grid(row=6, column=0, sticky="w", pady=5)
    subject_entry = tk.Entry(frame, width=40)
    subject_entry.grid(row=6, column=1, pady=5, padx=5)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    subject_entry.insert(0, f"Network Scan Report - {timestamp}")
    
    # Include CSV checkbox
    include_csv = tk.BooleanVar(value=True)
    tk.Checkbutton(frame, text="Attach CSV report", variable=include_csv).grid(row=7, column=0, columnspan=2, sticky="w", pady=5)
    
    # Save settings checkbox
    save_settings = tk.BooleanVar(value=True)
    tk.Checkbutton(frame, text="Save these settings for next time", variable=save_settings).grid(row=8, column=0, columnspan=2, sticky="w", pady=5)
    
    # Status label
    status_label = tk.Label(email_window, text="", fg="blue")
    status_label.pack(pady=5)
    
    def send_email():
        # Get values
        smtp_server = smtp_entry.get().strip()
        smtp_port = int(port_entry.get().strip())
        sender_email = sender_entry.get().strip()
        password = password_entry.get().strip()
        recipient_email = recipient_entry.get().strip()
        subject = subject_entry.get().strip()
        
        # Validate
        if not all([smtp_server, sender_email, password, recipient_email]):
            status_label.config(text="❌ Please fill all required fields", fg="red")
            return
        
        status_label.config(text="📧 Preparing email...", fg="blue")
        email_window.update()
        
        # Create email
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = recipient_email
        msg['Subject'] = subject
        
        # Create HTML body
        html_body = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; }}
                h2 {{ color: #2c3e50; }}
                .summary {{ background-color: #ecf0f1; padding: 10px; border-radius: 5px; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #3498db; color: white; }}
                tr:nth-child(even) {{ background-color: #f2f2f2; }}
                .port-list {{ font-family: monospace; }}
            </style>
        </head>
        <body>
            <h2>🔍 Network Scan Report</h2>
            <div class="summary">
                <p><strong>Scan Time:</strong> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
                <p><strong>Targets Scanned:</strong> {len(summaries)}</p>
                <p><strong>Total Open Ports Found:</strong> {sum(s['total_ports'] for s in summaries)}</p>
            </div>
            
            <h3>📊 Detailed Results</h3>
            <table>
                <tr>
                    <th>Target</th>
                    <th>Open Ports</th>
                    <th>OS Guess</th>
                </tr>
        """
        
        for s in summaries:
            ports_str = "<br>".join(s['open_ports'][:10]) if s['open_ports'] else "None"
            if len(s['open_ports']) > 10:
                ports_str += f"<br>... and {len(s['open_ports']) - 10} more"
            
            html_body += f"""
                <tr>
                    <td><strong>{s['target']}</strong></td>
                    <td class="port-list">{ports_str}</td>
                    <td>{s['os_guess']}</td>
                </tr>
            """
        
        html_body += """
            </table>
            <p style="font-size: 12px; color: gray; margin-top: 20px;">
            Generated by Automated Network Scanner v2.0
            </p>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(html_body, 'html'))
        
        # Attach CSV if requested
        attachment_file = None
        if include_csv.get():
            # Create temporary CSV
            attachment_file = f"scan_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            with open(attachment_file, 'w', newline='') as csvfile:
                fieldnames = ["Target", "Scan Time", "Total Open Ports", "Open Ports", "OS Guess"]
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                for s in summaries:
                    writer.writerow({
                        "Target": s["target"],
                        "Scan Time": s["timestamp"],
                        "Total Open Ports": s["total_ports"],
                        "Open Ports": ", ".join(s['open_ports']) if s['open_ports'] else "None",
                        "OS Guess": s["os_guess"]
                    })
            
            with open(attachment_file, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f'attachment; filename={attachment_file}')
                msg.attach(part)
        
        # Send email
        try:
            status_label.config(text="📤 Sending email...", fg="blue")
            email_window.update()
            
            # Connect to server
            if smtp_port == 465:  # SSL
                server = smtplib.SMTP_SSL(smtp_server, smtp_port)
            else:  # TLS
                server = smtplib.SMTP(smtp_server, smtp_port)
                server.starttls()
            
            server.login(sender_email, password)
            server.send_message(msg)
            server.quit()
            
            # Save settings if requested
            if save_settings.get():
                save_config({
                    "smtp_server": smtp_server,
                    "smtp_port": smtp_port,
                    "sender_email": sender_email,
                    "recipient_email": recipient_email,
                    "password": password if save_settings.get() else ""
                })
            
            # Clean up temp file
            if attachment_file and os.path.exists(attachment_file):
                os.remove(attachment_file)
            
            status_label.config(text="✅ Email sent successfully!", fg="green")
            messagebox.showinfo("Success", f"Email report sent to {recipient_email}")
            email_window.destroy()
            
        except Exception as e:
            status_label.config(text=f"❌ Failed: {str(e)[:50]}", fg="red")
            messagebox.showerror("Email Error", f"Failed to send email:\n{str(e)}")
    
    # Send button
    tk.Button(email_window, text="Send Report", command=send_email, bg="blue", fg="white", font=("Arial", 12), width=20).pack(pady=15)
    
    # Note about Gmail
    note_frame = tk.Frame(email_window)
    note_frame.pack(pady=10, padx=20)
    tk.Label(note_frame, text="💡 Gmail Users:", font=("Arial", 10, "bold")).pack(anchor="w")
    tk.Label(note_frame, text="Use an App Password (not your regular password).\nEnable 2FA and generate app password from Google Account.", 
             font=("Arial", 8), fg="gray", justify="left").pack(anchor="w")

def check_nmap():
    """Check if Nmap is installed on the system"""
    try:
        subprocess.run(["nmap", "--version"], capture_output=True, text=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def parse_nmap_output(output, target):
    """Parse Nmap output to create a summary"""
    summary = {
        "target": target,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "open_ports": [],
        "os_guess": "Not detected",
        "total_ports": 0
    }
    
    lines = output.split("\n")
    for line in lines:
        # Detect open ports
        if "/tcp" in line or "/udp" in line:
            parts = line.split()
            if len(parts) >= 3 and "open" in line:
                port_info = parts[0]
                service = parts[2] if len(parts) > 2 else "unknown"
                summary["open_ports"].append(f"{port_info} ({service})")
        
        # Detect OS guess
        if "OS guess:" in line or "Aggressive OS guesses:" in line:
            summary["os_guess"] = line.split(":")[-1].strip()[:50]
        elif "Running:" in line and "OS" not in summary["os_guess"]:
            summary["os_guess"] = line.replace("Running:", "").strip()[:50]
    
    summary["total_ports"] = len(summary["open_ports"])
    return summary

def export_to_csv(summaries):
    """Export scan summaries to CSV file"""
    if not summaries:
        messagebox.showwarning("Warning", "No data to export")
        return
    
    filename = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        title="Save CSV Report"
    )
    
    if filename:
        with open(filename, 'w', newline='') as csvfile:
            fieldnames = ["Target", "Scan Time", "Total Open Ports", "Open Ports", "OS Guess"]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for summary in summaries:
                writer.writerow({
                    "Target": summary["target"],
                    "Scan Time": summary["timestamp"],
                    "Total Open Ports": summary["total_ports"],
                    "Open Ports": ", ".join(summary["open_ports"]) if summary["open_ports"] else "None",
                    "OS Guess": summary["os_guess"]
                })
        messagebox.showinfo("Success", f"Report exported to {filename}")

def save_log(target, output, summary):
    """Save scan results with summary to log file"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    with open("scan_log.txt", "a") as file:
        file.write("\n" + "="*60 + "\n")
        file.write(f"Scan Time: {timestamp}\n")
        file.write(f"Target: {target}\n")
        file.write(f"Open Ports Found: {summary['total_ports']}\n")
        file.write(f"OS Guess: {summary['os_guess']}\n")
        file.write("="*60 + "\n")
        file.write(output)
        file.write("\n" + "-"*60 + "\n")
        file.write("SUMMARY:\n")
        file.write(f"  - Total open ports: {summary['total_ports']}\n")
        if summary['open_ports']:
            file.write(f"  - Open ports: {', '.join(summary['open_ports'])}\n")
        file.write(f"  - OS detection: {summary['os_guess']}\n")

def run_scan():
    global stop_scan
    stop_scan = False
    
    targets = entry_target.get()
    
    if not targets:
        messagebox.showerror("Error", "Please enter target(s)")
        return
    
    scan_type = scan_option.get()
    
    if "," in targets:
        target_list = [t.strip() for t in targets.split(",")]
    else:
        target_list = [targets]
    
    output_box.delete(1.0, tk.END)
    output_box.insert(tk.END, "▶ Scan started...\n")
    output_box.insert(tk.END, f"▶ Processing {len(target_list)} target(s)\n")
    output_box.insert(tk.END, f"▶ Scan type: {scan_type}\n")
    output_box.insert(tk.END, "▶ " + "="*50 + "\n\n")
    root.update()
    
    scan_summaries = []
    
    for i, target in enumerate(target_list):
        if stop_scan:
            output_box.insert(tk.END, f"\n⚠ Scan stopped by user at {target}\n")
            break
        
        output_box.insert(tk.END, f"\n[{i+1}/{len(target_list)}] Scanning {target}...\n")
        output_box.see(tk.END)
        root.update()
        
        try:
            command = ["nmap"]
            
            if scan_type == "Quick Scan":
                command += ["-F"]
            elif scan_type == "Service Scan":
                command += ["-sV"]
            elif scan_type == "Full Scan":
                command += ["-p-", "-sV"]
            
            command.append(target)
            
            # Run Nmap with timeout
            result = subprocess.run(command, capture_output=True, text=True, timeout=300)
            output = result.stdout
            
            # Parse and summarize
            summary = parse_nmap_output(output, target)
            scan_summaries.append(summary)
            
            # Display summary in GUI
            output_box.insert(tk.END, output + "\n")
            output_box.insert(tk.END, "-"*40 + "\n")
            output_box.insert(tk.END, f"📊 SUMMARY for {target}:\n")
            output_box.insert(tk.END, f"   - Open ports: {summary['total_ports']}\n")
            if summary['open_ports']:
                output_box.insert(tk.END, f"   - Details: {', '.join(summary['open_ports'][:5])}\n")
                if len(summary['open_ports']) > 5:
                    output_box.insert(tk.END, f"   - ... and {len(summary['open_ports']) - 5} more\n")
            output_box.insert(tk.END, f"   - OS guess: {summary['os_guess']}\n")
            output_box.insert(tk.END, "-"*40 + "\n\n")
            
            # Save to log
            save_log(target, output, summary)
            
        except subprocess.TimeoutExpired:
            output_box.insert(tk.END, f"❌ Error: Scan on {target} timed out (5 minutes)\n")
        except Exception as e:
            output_box.insert(tk.END, f"❌ Error scanning {target}: {e}\n")
        
        output_box.see(tk.END)
        root.update()
    
    # Final summary
    output_box.insert(tk.END, "\n" + "="*50 + "\n")
    output_box.insert(tk.END, "🎉 SCANNING COMPLETED!\n")
    output_box.insert(tk.END, f"   - Targets scanned: {len(scan_summaries)}\n")
    total_ports = sum(s['total_ports'] for s in scan_summaries)
    output_box.insert(tk.END, f"   - Total open ports found: {total_ports}\n")
    output_box.insert(tk.END, "="*50 + "\n")
    
    # Store summaries for export
    global last_summaries
    last_summaries = scan_summaries
    
    if scan_summaries:
        result_msg = f"Scanning completed!\nScanned {len(scan_summaries)} targets\nFound {total_ports} open ports"
        
        # Ask what to do with results
        response = messagebox.askyesnocancel(
            "Done", 
            f"{result_msg}\n\nDo you want to send the report via email?\n\n(Click No to export to CSV, Cancel to finish)"
        )
        
        if response:  # Yes - send email
            send_email_report(scan_summaries)
        elif response is False:  # No - export CSV
            export_to_csv(scan_summaries)

def stop_scanning():
    global stop_scan
    stop_scan = True
    output_box.insert(tk.END, "\n⚠ Stopping scan... Please wait.\n")
    root.update()

def run_scan_thread():
    """Run scan in separate thread to prevent GUI freezing"""
    btn_start.config(state=tk.DISABLED)
    btn_stop.config(state=tk.NORMAL)
    btn_export.config(state=tk.DISABLED)
    btn_email.config(state=tk.DISABLED)
    
    thread = threading.Thread(target=run_scan)
    thread.daemon = True
    thread.start()
    
    # Check when thread completes
    def check_thread():
        if thread.is_alive():
            root.after(500, check_thread)
        else:
            btn_start.config(state=tk.NORMAL)
            btn_stop.config(state=tk.DISABLED)
            btn_export.config(state=tk.NORMAL)
            btn_email.config(state=tk.NORMAL)
    
    root.after(500, check_thread)

def export_last_scan():
    """Export last scan results to CSV"""
    if 'last_summaries' in globals() and last_summaries:
        export_to_csv(last_summaries)
    else:
        messagebox.showwarning("Warning", "No scan data to export. Run a scan first.")

def email_last_scan():
    """Email last scan results"""
    if 'last_summaries' in globals() and last_summaries:
        send_email_report(last_summaries)
    else:
        messagebox.showwarning("Warning", "No scan data to send. Run a scan first.")

# ========== GUI Setup ==========
root = tk.Tk()
root.title("Automated Network Scanner v2.0 - with Email Reports")
root.geometry("800x650")

# Global variable to store summaries
last_summaries = []

# Check Nmap first
if not check_nmap():
    messagebox.showerror(
        "Nmap Not Found",
        "Nmap is not installed or not in PATH.\n\n"
        "Please install Nmap from https://nmap.org/download.html\n"
        "and make sure it's added to your system PATH."
    )
    root.after(1000, root.destroy)
else:
    # Title
    label_title = tk.Label(root, text="Network Scanner (Python + Nmap)", font=("Arial", 16, "bold"))
    label_title.pack(pady=10)
    
    # Target input
    label_target = tk.Label(root, text="Enter Target(s) (separate multiple with commas):")
    label_target.pack()
    
    entry_target = tk.Entry(root, width=60)
    entry_target.pack(pady=5)
    
    # Example hint
    hint_label = tk.Label(root, text="Example: 192.168.1.1, google.com, 10.0.0.1-50", font=("Arial", 8), fg="gray")
    hint_label.pack()
    
    # Scan type selection
    scan_option = tk.StringVar(value="Service Scan")
    label_scan = tk.Label(root, text="Select Scan Type:")
    label_scan.pack(pady=(10,0))
    
    scan_frame = tk.Frame(root)
    scan_frame.pack(pady=5)
    
    quick_rb = tk.Radiobutton(scan_frame, text="Quick Scan (-F)", variable=scan_option, value="Quick Scan")
    service_rb = tk.Radiobutton(scan_frame, text="Service Scan (-sV)", variable=scan_option, value="Service Scan")
    full_rb = tk.Radiobutton(scan_frame, text="Full Scan (-p- -sV)", variable=scan_option, value="Full Scan")
    
    quick_rb.pack(side=tk.LEFT, padx=10)
    service_rb.pack(side=tk.LEFT, padx=10)
    full_rb.pack(side=tk.LEFT, padx=10)
    
    # Buttons frame
    button_frame = tk.Frame(root)
    button_frame.pack(pady=10)
    
    btn_start = tk.Button(button_frame, text="▶ Start Scan", command=run_scan_thread, bg="green", fg="white", width=12)
    btn_start.pack(side=tk.LEFT, padx=5)
    
    btn_stop = tk.Button(button_frame, text="⏹ Stop Scan", command=stop_scanning, bg="red", fg="white", width=12, state=tk.DISABLED)
    btn_stop.pack(side=tk.LEFT, padx=5)
    
    btn_export = tk.Button(button_frame, text="📊 Export CSV", command=export_last_scan, bg="blue", fg="white", width=12)
    btn_export.pack(side=tk.LEFT, padx=5)
    
    btn_email = tk.Button(button_frame, text="📧 Email Report", command=email_last_scan, bg="orange", fg="white", width=12)
    btn_email.pack(side=tk.LEFT, padx=5)
    
    # Output area
    output_box = scrolledtext.ScrolledText(root, width=90, height=22, font=("Courier", 9))
    output_box.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
    
    # Status bar
    status_bar = tk.Label(root, text="Ready | Select targets and click Start Scan", bd=1, relief=tk.SUNKEN, anchor=tk.W)
    status_bar.pack(side=tk.BOTTOM, fill=tk.X)

