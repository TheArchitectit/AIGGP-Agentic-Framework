"""Behavioral self-test for scripts/scene_inventory.py (QA C1).

The gate used to call xml.etree.ElementTree.parse on .tscn files — which are
Godot's TEXT scene format, not XML — so every valid scene reported
"parse error" and the gate could not pass on ANY real input. These tests feed
the parser real minimal .tscn content: a connected button must pass, an
orphaned button must fail, a nested node path must not false-positive, and an
empty scope must read as NOTHING SCANNED rather than a clean pass.
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import scene_inventory as si  # noqa: E402

# spec: zig-engine-01, zig-ui-inv-01, screen-inv-01, screen-inv-02, gate-tscn-01
# (the behavioral self-test of scripts/scene_inventory.py; the two zig rows'
# named selectors live at the bottom of this file — DG02-U-179/180)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from game_regression import (  # noqa: E402
    ENGINE_PATTERNS,
    GAME_PATTERNS,
    detect_engine as gr_detect_engine,
    scan_file_for_patterns,
)

VALID_SCENE = """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/hud.gd" id="1"]

[node name="HUD" type="Control"]

[node name="Panel" type="PanelContainer" parent="."]

[node name="PlayButton" type="Button" parent="Panel"]
text = "Play"

[connection signal="pressed" from="Panel/PlayButton" to="." method="_on_play_pressed"]
"""

ORPHAN_SCENE = """[gd_scene format=3]

[node name="Menu" type="Control"]

[node name="QuitButton" type="Button" parent="."]
text = "Quit"
"""

# The same scene as ORPHAN_SCENE, plus the script it runs — no [connection]
# block, because the handler is wired in _ready(). This is what Godot's editor
# and its own docs produce, and what MergeKingdom's popups do.
CODE_WIRED_SCENE = """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://src/ui/Menu.gd" id="1"]

[node name="Menu" type="Control"]
script = ExtResource("1")

[node name="Panel" type="PanelContainer" parent="."]

[node name="QuitButton" type="Button" parent="Panel"]
text = "Quit"
"""

DIRECT_WIRING_SCRIPT = """extends Control

func _ready() -> void:
\t$Panel/QuitButton.pressed.connect(_on_quit)

func _on_quit() -> void:
\tget_tree().quit()
"""

ONREADY_WIRING_SCRIPT = """extends Control

@onready var quit_btn: Button = $Panel/QuitButton

func _ready() -> void:
\tquit_btn.pressed.connect(_on_quit)

func _on_quit() -> void:
\tget_tree().quit()
"""

# Wires a DIFFERENT button, so the scene's own button must stay an orphan.
OTHER_BUTTON_SCRIPT = """extends Control

func _ready() -> void:
\t$Panel/SomethingElse.pressed.connect(_on_other)
"""

COMMENTED_OUT_SCRIPT = """extends Control

func _ready() -> void:
\t# $Panel/QuitButton.pressed.connect(_on_quit)
\tpass
"""


def write_scene(root: Path, rel: str, content: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)


def write_tree(root: Path, script_src: str) -> None:
    """A scene plus the script it runs, mirroring a real Godot layout."""
    write_scene(root, "src/ui/Menu.tscn", CODE_WIRED_SCENE)
    write_scene(root, "src/ui/Menu.gd", script_src)


class TestTscnParsing(unittest.TestCase):
    def test_valid_scene_parses_and_connected_button_is_not_orphaned(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_scene(root, "src/UI/HUD.tscn", VALID_SCENE)
            buttons, connections, orphaned = si.parse_tscn_buttons(
                root / "src/UI/HUD.tscn")
        self.assertEqual(buttons, ["PlayButton"])
        self.assertEqual(len(connections), 1)
        self.assertEqual(orphaned, [],
                         "node-path connection must match the bare button name")

    def test_orphaned_button_detected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_scene(root, "src/UI/Menu.tscn", ORPHAN_SCENE)
            buttons, _, orphaned = si.parse_tscn_buttons(root / "src/UI/Menu.tscn")
        self.assertEqual(buttons, ["QuitButton"])
        self.assertEqual(orphaned, ["QuitButton"])

    def test_scan_project_passes_valid_scene(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_scene(root, "src/UI/HUD.tscn", VALID_SCENE)
            rc = si.scan_project(root)
        self.assertEqual(rc, 0, "a valid scene must PASS — QA C1 regression")

    def test_scan_project_fails_orphaned_scene(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_scene(root, "src/UI/Menu.tscn", ORPHAN_SCENE)
            rc = si.scan_project(root)
        self.assertEqual(rc, 1)

    def test_scenes_outside_src_are_discovered(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_scene(root, "scenes/Main.tscn", ORPHAN_SCENE)
            scenes = si.discover_scenes_godot(root)
        self.assertIn("scenes/Main.tscn", scenes,
                      "standard res://scenes layout must not be invisible")


class TestCodeSideWiring(unittest.TestCase):
    """A button wired from the scene's script is connected — the gate used to
    read .tscn connection blocks only, so every code-wired Godot UI read as
    orphaned (MergeKingdom 2026-10-25: 4 scenes / 8 buttons, all correctly
    wired). These tests pin both directions: code wiring clears the orphan, and
    a script that wires something else does not.
    """

    def test_resolve_scene_script_finds_the_root_scripts_resource(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_tree(root, DIRECT_WIRING_SCRIPT)
            script = si.resolve_scene_script(root / "src/ui/Menu.tscn", root)
        self.assertEqual(script.name, "Menu.gd")

    def test_direct_dollar_path_wiring_is_not_orphaned(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_tree(root, DIRECT_WIRING_SCRIPT)
            self.assertEqual(si.scan_project(root), 0)

    def test_onready_variable_wiring_is_not_orphaned(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_tree(root, ONREADY_WIRING_SCRIPT)
            self.assertEqual(si.scan_project(root), 0)

    def test_script_that_wires_another_button_leaves_the_orphan(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_tree(root, OTHER_BUTTON_SCRIPT)
            self.assertEqual(si.scan_project(root), 1,
                             "wiring a different node must not clear the orphan")

    def test_commented_out_wiring_still_reads_as_orphaned(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_tree(root, COMMENTED_OUT_SCRIPT)
            self.assertEqual(si.scan_project(root), 1,
                             "a commented-out connect() is not a handler")

    def test_scene_with_no_script_keeps_its_orphan(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_scene(root, "src/ui/Menu.tscn", ORPHAN_SCENE)
            self.assertEqual(si.scan_project(root), 1)

    def test_wired_paths_are_reported_as_a_set(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_tree(root, ONREADY_WIRING_SCRIPT)
            wired = si.parse_script_wiring(root / "src/ui/Menu.gd")
        self.assertEqual(wired, {"Panel/QuitButton"})


class TestNoVacuousGreen(unittest.TestCase):
    def test_empty_scope_is_nothing_scanned_not_pass(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            import io
            import contextlib
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = si.scan_project(root)
            out = buf.getvalue()
        self.assertEqual(rc, 0, "default stays non-blocking for non-Godot repos")
        self.assertIn("NOTHING SCANNED", out,
                      "zero scenes must not read as a clean pass")

    def test_fail_if_empty_exits_2(self):
        with tempfile.TemporaryDirectory() as td:
            rc = si.scan_project(Path(td), fail_if_empty=True)
        self.assertEqual(rc, 2)

    def test_cli_fail_if_empty_flag(self):
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run(
                [sys.executable,
                 str(Path(__file__).resolve().parent.parent /
                     "scripts/scene_inventory.py"),
                 "--root", td, "--fail-if-empty"],
                capture_output=True, text=True)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("NOTHING SCANNED", r.stdout)

    def test_write_report_records_scene_summary_and_skips_empty_scope(self):
        import json
        script = Path(__file__).resolve().parent.parent / "scripts/scene_inventory.py"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            subprocess.run([sys.executable, str(script), "--root", td, "--write-report"],
                           capture_output=True, text=True)
            report_path = root / ".guardrails" / "scene-inventory-report.json"
            self.assertFalse(report_path.exists(),
                             "NOTHING SCANNED must not write a scene report")
            write_scene(root, "src/UI/HUD.tscn", VALID_SCENE)
            r = subprocess.run([sys.executable, str(script), "--root", td, "--write-report"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(report_path.exists())
            doc = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(doc["summary"], {"scenes": 1, "failures": 0, "orphans": 0})


# === DG02-U-179 / DG02-U-180 — the row-bound selectors ======================
#
# The sealed DG-02 disposition recorded "No named behavioral selector for this
# requirement was established in the reviewed source" for zig-engine-01 and
# zig-ui-inv-01: scripts/scene_inventory.py carried the spec markers but no
# test node exercised engine detection or the Zig UI inventory. These classes
# are those selectors. They call the real gate functions (and the real CLI with
# an explicit --root) on fixture trees — no copies of any logic.

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "scene_inventory.py"

ZIG_WIRED_SCREEN = """\
const std = @import("std");

const Button = struct { label: []const u8, handler: []const u8 };

const menu_buttons = [_]Button{
    .{ .label = "Play", .handler = "onPlay" },
    .{ .label = "Quit", .handler = "onQuit" },
};

pub fn init() void {}
pub fn render() void {}
pub fn deinit() void {}

pub fn onPlay() void {
    _ = menu_buttons[0];
}

pub fn onQuit() void {
    _ = menu_buttons[1];
}
"""

ZIG_ORPHAN_SCREEN = """\
const Button = struct { label: []const u8, handler: []const u8 };

const menu_buttons = [_]Button{
    .{ .label = "Play", .handler = "onPlay" },
};

pub fn init() void {}

pub fn onPlay() void {}

pub fn onAbandonedHandler() void {}
"""

ZIG_INTERNALS_ONLY = """\
pub fn init() void {}
pub fn update() void {}
pub fn render() void {}
pub fn handle_input() void {}
pub fn deinit() void {}
"""

ZIG_CONTAINER = """\
pub fn mountScreens() void {}
"""


def write_file(root: Path, rel: str, content: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return p


class TestZigEngineDetection(unittest.TestCase):
    """zig-engine-01 (DG02-U-179): manifest engine first, then project
    markers, unknown never guessed — and BOTH game gates agree."""

    def test_a_zig_project_without_a_manifest_is_zig_opengl_in_both_gates(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_file(root, "build.zig", 'const std = @import("std");\n')
            write_file(root, "src/ui/menu.zig", ZIG_WIRED_SCREEN)
            self.assertEqual(si.detect_engine(root), "Zig + OpenGL")
            self.assertEqual(gr_detect_engine(root), "Zig + OpenGL",
                             "both game gates must agree (zig-engine-01)")
            # And the scene gate really dispatches the Zig UI scanner for it.
            r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)],
                               capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("detected engine: Zig + OpenGL", r.stdout)
        self.assertIn("src/ui/menu.zig", r.stdout,
                      "the Zig scanner must discover the src/ui screen")

    def test_the_manifest_engine_field_wins_over_project_markers(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_file(root, "game-manifest.json", '{"engine": "Godot"}')
            write_file(root, "build.zig", 'const std = @import("std");\n')
            self.assertEqual(si.detect_engine(root), "Godot")
            self.assertEqual(gr_detect_engine(root), "Godot")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_file(root, "game-manifest.json", '{"engine": "Zig + OpenGL"}')
            write_file(root, "project.godot", "[application]\n")
            self.assertEqual(si.detect_engine(root), "Zig + OpenGL")
            self.assertEqual(gr_detect_engine(root), "Zig + OpenGL")

    def test_an_unrecognized_engine_is_unknown_not_a_guess_in_both_gates(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_file(root, "game-manifest.json", '{"engine": "Flax Engine 9"}')
            self.assertEqual(si.detect_engine(root), "unknown",
                             "an unrecognized engine is treated as unknown, "
                             "never guessed (zig-engine-01)")
            self.assertEqual(gr_detect_engine(root), "unknown",
                             "both game gates must agree (zig-engine-01)")

    def test_the_zig_pattern_set_is_what_a_build_zig_project_gets(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_file(root, "build.zig", 'const std = @import("std");\n')
            src = write_file(root, "src/engine/main.zig",
                             "const s = std.mem.alloc(u8, 8);\n")
            engine = gr_detect_engine(root)
            patterns = ENGINE_PATTERNS.get(engine, GAME_PATTERNS)
            self.assertIs(patterns, ENGINE_PATTERNS["Zig + OpenGL"],
                          "a build.zig project must get the Zig pattern set")
            hits = scan_file_for_patterns(str(src), patterns)
        self.assertEqual([h["pattern"] for h in hits], ["ZIG_MEMORY"],
                         "the Zig pattern set must actually fire on a Zig hit")


class TestZigUiInventory(unittest.TestCase):
    """zig-ui-inv-01 (DG02-U-180): .zig screens under src/ui/, .label/.handler
    buttons, and a non-internal function no button references is an orphaned
    handler that fails the gate, naming the screen and the handler."""

    def test_discovery_is_confined_to_src_ui_and_honors_non_screen_files(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_file(root, "build.zig", 'const std = @import("std");\n')
            write_file(root, "src/ui/menu.zig", ZIG_WIRED_SCREEN)
            write_file(root, "src/ui/dispatch.zig", ZIG_CONTAINER)
            write_file(root, "src/engine/main.zig", ZIG_CONTAINER)
            screens = si.discover_zig_screens(root)
            self.assertEqual(screens, ["src/ui/dispatch.zig", "src/ui/menu.zig"])
            # The manifest exemption removes the container from screen duty.
            write_file(root, "game-manifest.json",
                       '{"engine": "Zig + OpenGL", '
                       '"scan": {"non_screen_files": ["src/ui/dispatch.zig"]}}')
            self.assertEqual(si.discover_zig_screens(root), ["src/ui/menu.zig"])

    def test_label_buttons_bind_their_adjacent_handlers(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            screen = write_file(root, "src/ui/menu.zig", ZIG_WIRED_SCREEN)
            buttons, handlers, orphans = si.parse_zig_handlers(str(screen))
        self.assertEqual({(b["label"], b["handler"]) for b in buttons},
                         {("Play", "onPlay"), ("Quit", "onQuit")})
        self.assertEqual(sorted(handlers), ["onPlay", "onQuit"],
                         "internal fns (init/render/deinit) are never handlers")
        self.assertEqual(orphans, [])

    def test_a_handler_with_no_connecting_button_fails_naming_screen_and_handler(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_file(root, "build.zig", 'const std = @import("std");\n')
            write_file(root, "src/ui/menu.zig", ZIG_ORPHAN_SCREEN)
            r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)],
                               capture_output=True, text=True)
        self.assertEqual(r.returncode, 1,
                         "an orphaned handler must fail the gate: "
                         + r.stdout + r.stderr)
        self.assertIn("src/ui/menu.zig", r.stdout, "the screen must be named")
        self.assertIn("onAbandonedHandler", r.stdout,
                      "the orphaned handler must be named")

    def test_internal_functions_alone_never_fail_the_gate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_file(root, "build.zig", 'const std = @import("std");\n')
            write_file(root, "src/ui/hud.zig", ZIG_INTERNALS_ONLY)
            r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)],
                               capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("ORPHAN", r.stdout)


if __name__ == "__main__":
    unittest.main()
