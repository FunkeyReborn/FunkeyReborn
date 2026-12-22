# Builds the starters for every platform into ./bin (needs Go 1.21+, nothing else).
set -e
cd "$(dirname "$0")"
mkdir -p bin/windows-x64 bin/linux-x64 bin/macos-arm64 bin/macos-x64
GOOS=windows GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags "-s -w -H=windowsgui" -o bin/windows-x64/FunkeyReborn.exe .
GOOS=linux   GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags "-s -w" -o bin/linux-x64/Play_FunkeyReborn .
GOOS=darwin  GOARCH=arm64 go build -buildvcs=false -trimpath -ldflags "-s -w" -o bin/macos-arm64/FunkeyReborn .
GOOS=darwin  GOARCH=amd64 go build -buildvcs=false -trimpath -ldflags "-s -w" -o bin/macos-x64/FunkeyReborn .
ls -l bin/*/*
