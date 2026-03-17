# Addon Dev Manager

> **A Blender addon for managing addon development projects efficiently — no ZIP, no reinstall.**

![Blender](https://img.shields.io/badge/Blender-5.0%2B-orange?logo=blender&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![Version](https://img.shields.io/badge/Version-1.1.0-green)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

---

## Table of Contents

- [About](#about)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
  - [Register a Single-File Project](#1-register-a-single-file-project)
  - [Register a Modular Folder Project](#2-register-a-modular-folder-project)
  - [Hot-Reload an Addon](#3-hot-reload-an-addon)
  - [Managing Projects](#4-managing-projects)
- [Generated File Structure](#generated-file-structure)
- [Keyboard Shortcut](#keyboard-shortcut)
- [Troubleshooting](#troubleshooting)
- [IDE Integration](#ide-integration)
- [Changelog](#changelog)

---

## About

The standard workflow for developing a Blender addon looks like this:

```
Edit code → ZIP folder → Install via Blender → Test → Repeat
```

This wastes time. **Addon Dev Manager** eliminates all of those extra steps by leveraging **symlinks** — Blender reads directly from your project folder in your IDE, and reloading takes a single keystroke.

```
Edit code in IDE → Ctrl+S → Shift+` in Blender → Done ✅
```

---

## Features

- **Register projects via file browser** — pick a `.py` file or `__init__.py`, everything else is automatic
- **Auto-detect addon type** — single file or modular folder, no manual configuration required
- **Automatic symlink creation** — links your project folder directly into Blender's addons directory
- **Auto-generate `dev_reload.py`** — a reload script is written into your project folder on registration
- **Project list panel** — all development projects displayed in one list inside the N-Panel
- **Per-project hot-reload** — individual reload button next to each item in the list
- **Keyboard shortcut** `Shift+`` — instantly reloads the currently active project
- **Open Folder** — opens the project folder directly in File Explorer / Finder
- **Remove project** — removes from list and deletes the symlink (with confirmation dialog)
- **Persistent storage** — project list is saved in Blender Preferences and survives restarts

---

## Requirements

| Requirement | Minimum Version |
|---|---|
| Blender | 5.0.0 |
| Python | 3.11 (bundled with Blender) |
| OS | Windows 10/11, macOS, Linux |

> **Windows only:** Creating symlinks requires Administrator privileges **or** Developer Mode enabled in Windows Settings.

---

## Installation

### 1. Download

Save `addon_dev_manager.py` to an easily accessible location.

### 2. Install in Blender

Open Blender, then navigate to:

```
Edit → Preferences → Add-ons → Install...
```

Select `addon_dev_manager.py` and enable it by checking its checkbox.

### 3. Enable Developer Mode (Windows — if not running as Admin)

```
Windows Settings → Privacy & Security → For Developers → Developer Mode → ON
```

With Developer Mode enabled, symlinks can be created without running Blender as Administrator.

### 4. Open the Panel

In the **3D Viewport**, open the **N-Panel** (press `N`), then select the **Dev Manager** tab.

---

## Usage

### 1. Register a Single-File Project

For addons that consist of a single `.py` file (e.g. `blenderHy_Integration.py`):

1. Click **Register Project** in the Dev Manager panel
2. Navigate to your addon's `.py` file
3. Click **Accept**

What happens automatically:
- A file symlink is created in Blender's addons directory
- `dev_reload.py` is generated in the same folder as the addon file
- The addon is enabled in Blender

**Resulting structure:**
```
project_folder/
├── blenderHy_Integration.py   ← your addon file
└── dev_reload.py              ← auto-generated
```

---

### 2. Register a Modular Folder Project

For addons that consist of multiple modules inside a folder, with `__init__.py` as the entry point:

1. Click **Register Project**
2. Navigate **into** your addon folder
3. Select the **`__init__.py`** file
4. Click **Accept**

Addon Dev Manager automatically detects that `__init__.py` was selected, uses the parent folder name as the `module_name`, and creates a folder symlink.

What happens automatically:
- A **folder symlink** is created in Blender's addons directory (using the project folder name)
- `dev_reload.py` is generated **inside** the addon folder
- The addon is enabled in Blender

**Resulting structure:**
```
blender_mogen/
├── __init__.py      ← select this file when registering
├── operators.py
├── panels.py
├── utils.py
└── dev_reload.py    ← auto-generated here
```

**In Blender's addons directory:**
```
addons/
└── blender_mogen/   ← folder symlink → C:\...\blender_mogen\
```

---

### 3. Hot-Reload an Addon

There are three ways to reload your addon after saving code changes:

#### A. Keyboard shortcut (fastest)
Make sure your cursor is in the **3D Viewport**, then press:
```
Shift + `
```
This reloads whichever project is currently **active/selected** in the list.

#### B. Reload button in the list
Click the **↻** icon to the right of any project name in the list. This reloads that specific project without needing to select it first.

#### C. Reload button in the detail panel
Select a project from the list, then click the **Reload** button in the detail section below.

---

### 4. Managing Projects

#### Selecting the Active Project
Click a project name in the list. Its details (name, type, path) will appear below the list, and `Shift+\`` will target that project for reload.

#### Open Folder in Explorer
Click the **Open Folder** button in the active project's detail section. This opens the project folder in File Explorer (Windows), Finder (macOS), or the default file manager (Linux).

#### Remove a Project
Click the 🗑️ icon in the project detail section. A confirmation dialog will appear. Once confirmed:
- The addon is disabled in Blender
- The symlink is deleted from Blender's addons directory
- The project is removed from the list

> **Note:** The `dev_reload.py` file in your project folder is **not** automatically deleted, so you can keep it as a reference or use it manually if needed.

---

## Generated File Structure

### `dev_reload.py`

This file is auto-generated in your project folder upon registration. Its contents:

```python
import bpy
import sys

ADDON_NAME = "your_module_name"

def reload_addon():
    bpy.ops.preferences.addon_disable(module=ADDON_NAME)
    mods_to_remove = [key for key in sys.modules if key.startswith(ADDON_NAME)]
    for mod in mods_to_remove:
        del sys.modules[mod]
    bpy.ops.preferences.addon_enable(module=ADDON_NAME)
    print(f"✅ Addon '{ADDON_NAME}' reloaded!")

reload_addon()
```

How it works:
1. Disables the addon (unregisters all classes)
2. Removes all addon modules from Python's module cache (`sys.modules`)
3. Re-enables the addon (reimports from disk and re-registers all classes)

If this file is ever deleted or goes missing, Addon Dev Manager will **recreate it automatically** the next time you press Reload.

---

## Keyboard Shortcut

| Shortcut | Action | Context |
|---|---|---|
| `Shift + `` | Reload the active project in the list | 3D Viewport |

This shortcut is registered automatically when the addon is enabled and removed cleanly when it is disabled, so it will not permanently conflict with Blender's keymap.

> `Shift+`` was chosen because it is unused by Blender's default keymap in the 3D Viewport. `Alt+R` was avoided due to its conflict with **Clear Rotation**.

---

## Troubleshooting

### ❌ "Failed to create symlink" on Register

**Cause:** Blender does not have permission to create symlinks on Windows.

**Solution A — Developer Mode (recommended):**
```
Windows Settings → Privacy & Security → For Developers → Developer Mode → ON
```

**Solution B — Run as Administrator:**
Right-click the Blender shortcut → **Run as administrator**.

---

### ❌ Addon does not appear in the Add-ons list after Register

**Possible causes:**
- The addon's `bl_info` is invalid or there is a syntax error in the file
- Another addon with the same module name is already installed

**Solution:**
1. Open the **Blender System Console** (`Window → Toggle System Console`) and check for error messages
2. Ensure no other addon with the same name exists in the addons directory

---

### ❌ Reload does not seem to apply changes

**Cause:** The change was made outside the scope of a hot-reload — for example, modifying `bl_info`, renaming a class, or restructuring the registration block.

**Solution:**
- For minor changes (operator logic, UI panel layout): hot-reload is sufficient
- For changes to `bl_info`, class names, or the `register()` / `unregister()` structure: a full Blender restart is required

---

### ❌ `Shift+`` shortcut does not work

**Possible cause:** The cursor is not hovering over the 3D Viewport when the shortcut is pressed.

**Solution:** Click once inside the 3D Viewport to focus it, then press `Shift+``.

---

### ❌ Project list is empty after restarting Blender

**Cause:** Blender Preferences were not saved after registration.

**Solution:** After registering a project, save preferences via:
```
Edit → Preferences → ☰ (hamburger menu) → Save Preferences
```
Or enable **Auto-Save Preferences** in the Preferences window.

---

## IDE Integration

### `bpy` Autocomplete (fake-bpy-module)

To enable `bpy` autocomplete and type hints in your IDE, install `fake-bpy-module`:

```bash
pip install fake-bpy-module-latest
```

Or for a specific Blender version:

```bash
pip install fake-bpy-module-4-3
```

Then point your IDE's Python interpreter to the environment where this package is installed.

### Antigravity IDE

Antigravity is a lightweight web-based IDE well suited for Blender addon development. Recommended workflow:

1. Open the project folder in Antigravity
2. Edit the addon file
3. Press `Ctrl+S` to save
4. Switch to Blender and press `Shift+`` to reload
5. Inspect the changes in the panel immediately

No ZIP process or reinstall required at any point.

### VS Code

Add the following to your project's `.vscode/settings.json`:

```json
{
  "python.defaultInterpreterPath": "path/to/env/with/fake-bpy",
  "python.analysis.extraPaths": [
    "path/to/fake-bpy-module"
  ]
}
```

---

## Changelog

### v1.1.0
- ✅ Added support for **modular folder addons** (`__init__.py` auto-detection)
- ✅ Auto-detect project type: single file vs modular folder
- ✅ `dev_reload.py` placement adapts to project type (inside folder for modular, alongside file for single)
- ✅ Distinct icons in the list: 📄 single file, 📁 modular folder
- ✅ Project type badge shown in the detail panel
- ✅ `Open Folder` now resolves the correct directory for both project types
- ✅ `remove_symlink` correctly handles folder symlinks across all supported OS

### v1.0.0
- ✅ Initial release
- ✅ Register single-file `.py` addons
- ✅ Auto-generate `dev_reload.py`
- ✅ Automatic file symlink creation into Blender's addons directory
- ✅ Project list panel in the N-Panel
- ✅ Per-project reload button
- ✅ `Shift+`` shortcut for reloading the active project
- ✅ Open Folder button
- ✅ Remove project with confirmation dialog

---

## License

MIT License — free to use, modify, and distribute.

---

*Created by **Putra Tegar** to accelerate the Blender addon development workflow.*
