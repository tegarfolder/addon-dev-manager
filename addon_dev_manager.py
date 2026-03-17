
bl_info = {
    "name"       : "Addon Dev Manager",
    "author"     : "Putra Tegar",
    "version"    : (1, 0, 0),
    "blender"    : (5, 0, 0),
    "location"   : "View3D › N-Panel › Dev Manager",
    "description": "Register, hot-reload, dan manage addon development projects (single file & modular)",
    "category"   : "Development",
}

import bpy
import os
import sys
from bpy.props import StringProperty, CollectionProperty, IntProperty, BoolProperty
from bpy.types import Panel, Operator, AddonPreferences, PropertyGroup, UIList


# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────

RELOAD_SCRIPT_NAME = "dev_reload.py"

RELOAD_SCRIPT_TEMPLATE = '''\
import bpy
import sys

ADDON_NAME = "{module_name}"

def reload_addon():
    bpy.ops.preferences.addon_disable(module=ADDON_NAME)
    mods_to_remove = [key for key in sys.modules if key.startswith(ADDON_NAME)]
    for mod in mods_to_remove:
        del sys.modules[mod]
    bpy.ops.preferences.addon_enable(module=ADDON_NAME)
    print(f"\\u2705 Addon \\'{{ADDON_NAME}}\\' reloaded!")

reload_addon()
'''


# ─────────────────────────────────────────────
# PROPERTY GROUP — satu project item
# ─────────────────────────────────────────────

class DEVMGR_ProjectItem(PropertyGroup):
    display_name : StringProperty(name="Name")
    module_name  : StringProperty(name="Module")
    source_path  : StringProperty(name="Path")
    # True  = modular addon (folder dengan __init__.py)
    # False = single-file addon (.py)
    is_folder    : BoolProperty(name="Is Folder", default=False)


# ─────────────────────────────────────────────
# ADDON PREFERENCES
# ─────────────────────────────────────────────

class DEVMGR_Preferences(AddonPreferences):
    bl_idname = __name__

    projects             : CollectionProperty(type=DEVMGR_ProjectItem)
    active_project_index : IntProperty(default=0)

    def draw(self, context):
        self.layout.label(text="Project list tersimpan di sini secara otomatis.", icon="INFO")


# ─────────────────────────────────────────────
# UTILITIES
# ─────────────────────────────────────────────

def get_prefs(context):
    return context.preferences.addons[__name__].preferences


def get_addons_dir():
    return bpy.utils.user_resource('SCRIPTS', path='addons')


def get_reload_script_path(source_path: str, is_folder: bool) -> str:
    """
    - Addon folder : dev_reload.py exists in folder project
    - Single file  : dev_reload.py exists in parent folder of the .py file
    """
    if is_folder:
        return os.path.join(source_path, RELOAD_SCRIPT_NAME)
    else:
        return os.path.join(os.path.dirname(source_path), RELOAD_SCRIPT_NAME)


def create_symlink(source_path: str, module_name: str, is_folder: bool) -> tuple[bool, str]:
    """Create symlink to Blender addons dir. Return (success, message)."""
    addons_dir = get_addons_dir()

    if is_folder:
        symlink_dst = os.path.join(addons_dir, module_name)
        if os.path.islink(symlink_dst):
            try:
                os.unlink(symlink_dst)
            except Exception:
                os.rmdir(symlink_dst)
        elif os.path.isdir(symlink_dst):
            return False, (
                f"Folder '{symlink_dst}' existed and not symlink. "
                "Delete manually first from addons folder."
            )
        try:
            os.symlink(source_path, symlink_dst, target_is_directory=True)
            return True, symlink_dst
        except OSError as e:
            return False, str(e)
    else:
        symlink_dst = os.path.join(addons_dir, module_name + ".py")
        if os.path.islink(symlink_dst) or os.path.exists(symlink_dst):
            os.remove(symlink_dst)
        try:
            os.symlink(source_path, symlink_dst)
            return True, symlink_dst
        except OSError as e:
            return False, str(e)


def remove_symlink(module_name: str, is_folder: bool):
    addons_dir = get_addons_dir()
    if is_folder:
        symlink_dst = os.path.join(addons_dir, module_name)
        if os.path.islink(symlink_dst):
            try:
                os.unlink(symlink_dst)
            except Exception:
                os.rmdir(symlink_dst)
    else:
        symlink_dst = os.path.join(addons_dir, module_name + ".py")
        if os.path.islink(symlink_dst):
            os.remove(symlink_dst)


def write_reload_script(source_path: str, module_name: str, is_folder: bool) -> str:
    reload_path = get_reload_script_path(source_path, is_folder)
    content     = RELOAD_SCRIPT_TEMPLATE.format(module_name=module_name)
    with open(reload_path, 'w', encoding='utf-8') as f:
        f.write(content)
    return reload_path


def do_reload(source_path: str, module_name: str, is_folder: bool) -> tuple[bool, str]:
    reload_path = get_reload_script_path(source_path, is_folder)
    if not os.path.exists(reload_path):
        write_reload_script(source_path, module_name, is_folder)
    try:
        with open(reload_path, 'r', encoding='utf-8') as f:
            code = f.read()
        exec(compile(code, reload_path, 'exec'), {})
        return True, f"'{module_name}' reloaded!"
    except Exception as e:
        return False, str(e)


# ─────────────────────────────────────────────
# UI LIST
# ─────────────────────────────────────────────

class DEVMGR_UL_ProjectList(UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname):
        if self.layout_type in {'DEFAULT', 'COMPACT'}:
            row = layout.row(align=True)
            ico = 'FILE_FOLDER' if item.is_folder else 'SCRIPT'
            row.label(text=item.display_name, icon=ico)

            op = row.operator("devmgr.reload_project", text="", icon="FILE_REFRESH", emboss=True)
            op.module_name = item.module_name
            op.source_path = item.source_path
            op.is_folder   = item.is_folder

        elif self.layout_type == 'GRID':
            layout.alignment = 'CENTER'
            ico = 'FILE_FOLDER' if item.is_folder else 'SCRIPT'
            layout.label(text=item.display_name, icon=ico)


# ─────────────────────────────────────────────
# OPERATORS
# ─────────────────────────────────────────────

class DEVMGR_OT_AddProject(Operator):
    """Register addon as a development project.
    Select a normal .py file → single-file addon
    Select __init__.py → modular folder addon (auto-detect)"""
    bl_idname = "devmgr.add_project"
    bl_label  = "Register Project"

    filepath    : StringProperty(subtype='FILE_PATH')
    filter_glob : StringProperty(default="*.py", options={'HIDDEN'})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        fp = self.filepath

        if not fp.endswith('.py'):
            self.report({'ERROR'}, "Select a .py file (or __init__.py for modular addon)!")
            return {'CANCELLED'}

        if not os.path.isfile(fp):
            self.report({'ERROR'}, f"File not found: {fp}")
            return {'CANCELLED'}

        filename  = os.path.basename(fp)
        is_folder = (filename == "__init__.py")

        if is_folder:
            # Modular: ambil nama & path dari folder parent
            folder_path = os.path.dirname(fp)
            module_name = os.path.basename(folder_path)
            source_path = folder_path
        else:
            module_name = filename[:-3]
            source_path = fp

        prefs = get_prefs(context)

        # Cek duplikat
        for p in prefs.projects:
            if p.module_name == module_name:
                self.report({'WARNING'}, f"'{module_name}' already registered!")
                return {'CANCELLED'}

        # 1 — Symlink
        ok, msg = create_symlink(source_path, module_name, is_folder)
        if not ok:
            self.report({'ERROR'},
                f"Failed to create symlink: {msg}\n"
                "Ensure Blender is running as Administrator, "
                "or enable Developer Mode in Windows Settings.")
            return {'CANCELLED'}

        # 2 — Generate dev_reload.py
        write_reload_script(source_path, module_name, is_folder)

        # 3 — Enable addon
        try:
            bpy.ops.preferences.addon_enable(module=module_name)
        except Exception as e:
            self.report({'WARNING'}, f"Symlink OK, but failed to enable addon automatically: {e}")

        # 4 — Simpan ke list
        item              = prefs.projects.add()
        item.display_name = module_name
        item.module_name  = module_name
        item.source_path  = source_path
        item.is_folder    = is_folder
        prefs.active_project_index = len(prefs.projects) - 1

        kind = "modular folder" if is_folder else "single file"
        self.report({'INFO'}, f"✅ '{module_name}' ({kind}) successfully registered!")
        return {'FINISHED'}


# ──────────────────────────────────────────────

class DEVMGR_OT_ReloadProject(Operator):
    """Hot-reload satu addon project"""
    bl_idname = "devmgr.reload_project"
    bl_label  = "Reload Addon"

    module_name : StringProperty()
    source_path : StringProperty()
    is_folder   : BoolProperty(default=False)

    def execute(self, context):
        if not self.module_name or not self.source_path:
            self.report({'ERROR'}, "Project data incomplete.")
            return {'CANCELLED'}

        ok, msg = do_reload(self.source_path, self.module_name, self.is_folder)
        if ok:
            self.report({'INFO'}, f"✅ {msg}")
        else:
            self.report({'ERROR'}, f"Reload failed: {msg}")
        return {'FINISHED'}


# ──────────────────────────────────────────────

class DEVMGR_OT_ReloadActive(Operator):
    """Hot-reload project yang aktif di list (Shift+`)"""
    bl_idname = "devmgr.reload_active"
    bl_label  = "Reload Active Project"

    def execute(self, context):
        prefs = get_prefs(context)
        if not prefs.projects:
            self.report({'WARNING'}, "No project registered.")
            return {'CANCELLED'}

        idx = min(prefs.active_project_index, len(prefs.projects) - 1)
        p   = prefs.projects[idx]

        ok, msg = do_reload(p.source_path, p.module_name, p.is_folder)
        if ok:
            self.report({'INFO'}, f"✅ {msg}")
        else:
            self.report({'ERROR'}, f"Reload failed: {msg}")
        return {'FINISHED'}


# ──────────────────────────────────────────────

class DEVMGR_OT_RemoveProject(Operator):
    """Remove project from list and remove symlink"""
    bl_idname  = "devmgr.remove_project"
    bl_label   = "Remove Project"
    bl_options = {'INTERNAL'}

    index: IntProperty()

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        prefs = get_prefs(context)

        if not (0 <= self.index < len(prefs.projects)):
            self.report({'ERROR'}, "Project index is not valid.")
            return {'CANCELLED'}

        p    = prefs.projects[self.index]
        name = p.module_name

        try:
            bpy.ops.preferences.addon_disable(module=name)
        except Exception:
            pass

        remove_symlink(name, p.is_folder)
        prefs.projects.remove(self.index)
        prefs.active_project_index = max(0, self.index - 1)

        self.report({'INFO'}, f"Project '{name}' deleted.")
        return {'FINISHED'}


# ──────────────────────────────────────────────

class DEVMGR_OT_OpenProjectFolder(Operator):
    """Buka folder project di File Explorer"""
    bl_idname = "devmgr.open_folder"
    bl_label  = "Open Folder"

    source_path : StringProperty()
    is_folder   : BoolProperty(default=False)

    def execute(self, context):
        folder = self.source_path if self.is_folder else os.path.dirname(self.source_path)

        if os.path.isdir(folder):
            import subprocess, platform
            sys_name = platform.system()
            if sys_name == "Windows":
                subprocess.Popen(f'explorer "{folder}"')
            elif sys_name == "Darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
        else:
            self.report({'ERROR'}, f"Folder tidak ditemukan: {folder}")
        return {'FINISHED'}


# ─────────────────────────────────────────────
# PANEL
# ─────────────────────────────────────────────

class DEVMGR_PT_Panel(Panel):
    bl_label       = "Addon Dev Manager"
    bl_idname      = "DEVMGR_PT_panel"
    bl_space_type  = "VIEW_3D"
    bl_region_type = "UI"
    bl_category    = "Dev Manager"

    def draw(self, context):
        layout = self.layout
        prefs  = get_prefs(context)

        # ── Header ────────────────────────────
        row = layout.row(align=True)
        row.operator("devmgr.add_project",   text="Register Project", icon="ADD")
        row.operator("devmgr.reload_active", text="",                 icon="FILE_REFRESH")

        layout.separator(factor=0.5)

        if not prefs.projects:
            box = layout.box()
            box.enabled = False
            box.label(text="No project registered yet.", icon="INFO")
            # box.label(text="• .py → single file addon", icon="SCRIPT")
            # box.label(text="• __init__.py → modular folder addon", icon="FILE_FOLDER")
            return

        # ── Project List ──────────────────────
        layout.template_list(
            "DEVMGR_UL_ProjectList", "",
            prefs, "projects",
            prefs, "active_project_index",
            rows=max(2, min(len(prefs.projects), 5)),
        )

        # ── Detail project aktif ──────────────
        idx = prefs.active_project_index
        if 0 <= idx < len(prefs.projects):
            p = prefs.projects[idx]

            box = layout.box()
            col = box.column(align=True)

            kind_icon = "FILE_FOLDER" if p.is_folder else "SCRIPT"
            kind_text = "Modular (folder)" if p.is_folder else "Single file"
            col.label(text=f"{p.display_name}  ·  {kind_text}", icon=kind_icon)

            path_display = p.source_path
            if len(path_display) > 45:
                path_display = "…" + path_display[-44:]
            col.label(text=path_display, icon="FILEBROWSER")

            layout.separator(factor=0.3)

            row = layout.row(align=True)

            op_r = row.operator("devmgr.reload_project", text="Reload", icon="FILE_REFRESH")
            op_r.module_name = p.module_name
            op_r.source_path = p.source_path
            op_r.is_folder   = p.is_folder

            op_f = row.operator("devmgr.open_folder", text="Open Folder", icon="FILE_FOLDER")
            op_f.source_path = p.source_path
            op_f.is_folder   = p.is_folder

            op_x = row.operator("devmgr.remove_project", text="", icon="TRASH")
            op_x.index = idx

        # ── Hint shortcut ─────────────────────
        layout.separator(factor=0.3)
        row = layout.row()
        row.enabled = False
        row.label(text="Shift+` → Reload Active Project", icon="KEYINGSET")


# ─────────────────────────────────────────────
# KEYMAP
# ─────────────────────────────────────────────

_keymaps = []

def register_keymap():
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon
    if kc:
        km  = kc.keymaps.new(name='3D View', space_type='VIEW_3D')
        kmi = km.keymap_items.new(
            "devmgr.reload_active",
            'ACCENT_GRAVE', 'PRESS', shift=True
        )
        _keymaps.append((km, kmi))

def unregister_keymap():
    for km, kmi in _keymaps:
        km.keymap_items.remove(kmi)
    _keymaps.clear()


# ─────────────────────────────────────────────
# REGISTRATION
# ─────────────────────────────────────────────

classes = (
    DEVMGR_ProjectItem,
    DEVMGR_Preferences,
    DEVMGR_UL_ProjectList,
    DEVMGR_OT_AddProject,
    DEVMGR_OT_ReloadProject,
    DEVMGR_OT_ReloadActive,
    DEVMGR_OT_RemoveProject,
    DEVMGR_OT_OpenProjectFolder,
    DEVMGR_PT_Panel,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    register_keymap()


def unregister():
    unregister_keymap()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
