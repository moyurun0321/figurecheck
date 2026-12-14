// FigureCheck's online launcher opens only the official workspace.
package main

import (
	"os"
	"os/exec"
)

var version string

func main() {
	url := "https://figurecheck.app/app?mac=" + version
	if len(os.Args) == 2 && os.Args[1] == "--check" {
		if version == "" {
			os.Exit(1)
		}
		os.Stdout.WriteString(url + "\n")
		return
	}
	// Use the installed browser profile for existing saves and sign-in.
	for _, app := range []string{"Google Chrome", "Microsoft Edge"} {
		if _, err := os.Stat("/Applications/" + app + ".app"); err == nil {
			if exec.Command("/usr/bin/open", "-n", "-a", app, "--args", "--app="+url).Run() == nil {
				return
			}
		}
	}
	if exec.Command("/usr/bin/open", url).Run() != nil {
		os.Exit(1)
	}
}
