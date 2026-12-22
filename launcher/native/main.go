// FunkeyReborn native starter: finds the bundled Python (FunkeyReborn/runtime) and runs launcher/launcher.py.
// Windows: FunkeyReborn.exe (no console window).  Linux: Play_FunkeyReborn (a folder named FunkeyReborn already exists).  macOS: FunkeyReborn.app.
// It sits in the game folder, next to Main.swf.  Build all platforms with build.sh (needs Go, nothing else).
package main

import (
	"bytes"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
)

func gameRoot() string {
	exe, err := os.Executable()
	if err != nil {
		exe = os.Args[0]
	}
	if r, e := filepath.EvalSymlinks(exe); e == nil {
		exe = r
	}
	dir := filepath.Dir(exe)
	// macOS bundle: <game>/FunkeyReborn.app/Contents/MacOS/FunkeyReborn -> <game>
	if runtime.GOOS == "darwin" && strings.Contains(dir, ".app"+string(filepath.Separator)+"Contents") {
		for d := dir; d != filepath.Dir(d); d = filepath.Dir(d) {
			if strings.HasSuffix(d, ".app") {
				return filepath.Dir(d)
			}
		}
	}
	return dir
}

func platName() string {
	arch := "x64"
	if runtime.GOARCH == "arm64" {
		arch = "arm64"
	}
	os_ := map[string]string{"windows": "windows", "linux": "linux", "darwin": "macos"}[runtime.GOOS]
	return os_ + "-" + arch
}

// runtime/<platform>/python (all-in-one packages), or runtime/python (single platform packages)
func pythonCandidates(fr string) [][]string {
	var c [][]string
	for _, rt := range []string{filepath.Join(fr, "runtime", platName(), "python"), filepath.Join(fr, "runtime", "python")} {
		if runtime.GOOS == "windows" {
			c = append(c, []string{filepath.Join(rt, "python.exe")})
		} else {
			c = append(c, []string{filepath.Join(rt, "bin", "python3")})
		}
	}
	if runtime.GOOS == "windows" {
		c = append(c, []string{"py", "-3"}, []string{"python"})
	} else {
		c = append(c, []string{"python3"}, []string{"python"})
	}
	return c
}

func findPython(fr string) []string {
	for _, c := range pythonCandidates(fr) {
		if filepath.IsAbs(c[0]) {
			if st, err := os.Stat(c[0]); err == nil && !st.IsDir() {
				return c
			}
			continue
		}
		if p, err := exec.LookPath(c[0]); err == nil {
			return append([]string{p}, c[1:]...)
		}
	}
	return nil
}

func fail(msg string) {
	showError("FunkeyReborn", msg)
	os.Exit(1)
}

func main() {
	root := gameRoot()
	fr := filepath.Join(root, "FunkeyReborn")
	script := filepath.Join(fr, "launcher", "launcher.py")
	if _, err := os.Stat(script); err != nil {
		fail("FunkeyReborn folder not found next to this program:\n" + fr + "\n\nExtract the whole package into the game folder (next to Main.swf).")
	}
	if _, err := os.Stat(filepath.Join(root, "Main.swf")); err != nil {
		fail("Main.swf not found in:\n" + root + "\n\nFunkeyReborn must sit inside the U.B. Funkeys game folder.")
	}
	py := findPython(fr)
	if py == nil {
		fail("Python was not found.\n\nThe package should contain FunkeyReborn/runtime/python. Re-extract the full package, or install Python 3.")
	}
	args := os.Args[1:]
	target := script
	if len(args) > 0 && args[0] == "--rebuild" { // patch Main.swf and compile the mods again
		target = filepath.Join(fr, "core", "build.py")
		args = append([]string{root}, args[1:]...)
		if st, e := os.Stat(filepath.Join(root, "Mods")); e == nil && st.IsDir() {
			args = append(args, "--mods", filepath.Join(root, "Mods"))
		}
	}
	cmd := exec.Command(py[0], append(append(py[1:], target), args...)...)
	cmd.Dir = filepath.Dir(target)
	cmd.Env = append(os.Environ(), "PYTHONNOUSERSITE=1", "PYTHONIOENCODING=utf-8", "FK_GAME="+root)
	var out bytes.Buffer
	if hideConsole(cmd) { // no console window: keep the output for the error box
		cmd.Stdout, cmd.Stderr = &out, &out
	} else {
		cmd.Stdout, cmd.Stderr, cmd.Stdin = os.Stdout, os.Stderr, os.Stdin
	}
	err := cmd.Run()
	if err != nil {
		code := 1
		if ee, ok := err.(*exec.ExitError); ok {
			code = ee.ExitCode()
		}
		text := strings.TrimSpace(out.String())
		if len(text) > 900 {
			text = "..." + text[len(text)-900:]
		}
		if text == "" {
			text = err.Error()
		}
		showError("FunkeyReborn", fmt.Sprintf("The launcher stopped (code %d).\n\n%s\n\nDetails: FunkeyReborn/launcher/launcher.log", code, text))
		os.Exit(code)
	}
}
