//go:build windows

package main

import (
	"os/exec"
	"syscall"
	"unsafe"
)

// hideConsole runs the child without a console window (the exe itself is a GUI program).
func hideConsole(cmd *exec.Cmd) bool {
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: 0x08000000}
	return true
}

func showError(title, msg string) {
	t, _ := syscall.UTF16PtrFromString(title)
	m, _ := syscall.UTF16PtrFromString(msg)
	syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0, uintptr(unsafe.Pointer(m)), uintptr(unsafe.Pointer(t)), 0x10)
}
