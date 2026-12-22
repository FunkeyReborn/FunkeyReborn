//go:build !windows

package main

import (
	"fmt"
	"os"
	"os/exec"
	"runtime"
)

func hideConsole(cmd *exec.Cmd) bool { return false }

func showError(title, msg string) {
	fmt.Fprintln(os.Stderr, title+": "+msg)
	if runtime.GOOS == "darwin" { // started from Finder there is no terminal: show a dialog too
		exec.Command("osascript", "-e", fmt.Sprintf("display dialog %q with title %q buttons {\"OK\"} with icon stop", msg, title)).Run()
	}
}
