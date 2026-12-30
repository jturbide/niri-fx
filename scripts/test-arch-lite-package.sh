#!/usr/bin/env bash
# Install, switch and remove niri-fx-lite only inside a disposable Arch container.
set -euo pipefail

if [[ ${NIRIFX_ARCH_PACKAGE_CONTAINER:-} != 1 ]] ||
    [[ ! -f /.dockerenv && ! -f /run/.containerenv ]]; then
    printf '%s\n' 'Refusing host execution: use a disposable container with NIRIFX_ARCH_PACKAGE_CONTAINER=1.' >&2
    exit 2
fi
if [[ $EUID != 0 || $# -lt 2 || $# -gt 3 ]]; then
    printf '%s\n' 'Usage as container root: test-arch-lite-package.sh OUTPUT LITE_ARCHIVE [COMPLETE_ARCHIVE]' >&2
    exit 2
fi
# shellcheck source=/dev/null
source /etc/os-release
if [[ $ID != arch ]]; then
    printf '%s\n' 'This acceptance check requires a disposable official Arch Linux container.' >&2
    exit 2
fi
output=$(realpath -m -- "$1")
lite=$(realpath -- "$2")
complete=${3:+$(realpath -- "$3")}
mkdir -p -- "$output"
work=$(mktemp -d /tmp/nirifx-arch-lite.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
chmod 755 "$work"
home=$work/home
useradd --system --user-group --home-dir "$home" --create-home nirifx-lite
install -d -o nirifx-lite -g nirifx-lite "$home/.config" "$home/.config/niri" "$work/user"
printf '%s\n' 'animations { slowdown 1.0; }' > "$home/.config/niri/config.kdl"
chown nirifx-lite:nirifx-lite "$home/.config/niri/config.kdl"
as_user() {
    runuser -u nirifx-lite -- env -i HOME="$home" PATH=/usr/bin LANG=C.UTF-8 \
        PYTHONDONTWRITEBYTECODE=1 timeout 180s "$@"
}
user_files() { (cd "$home" && find . -type f -print0 | sort -z | xargs -0 sha256sum); }
# Container images may leave out documentation; record missing files as such.
stock_files() { pacman -Qql niri | grep -v '/$' | xargs sha256sum 2>&1 || true; }
entry=/usr/share/wayland-sessions/niri-fx-packaged.desktop
refuse() {
    if "$@" > "$output/refusal.txt" 2>&1; then
        printf 'Unexpectedly succeeded: %s\n' "$*" >&2
        exit 1
    fi
    cat "$output/refusal.txt"
}
# pacman declines a conflict by default; answering yes accepts the replacement.
replace_with() { pacman -U "$1" < <(yes) > "$output/replace.txt" 2>&1 || { cat "$output/replace.txt" >&2; exit 1; }; }

stock_files > "$output/stock-before.txt"
user_files > "$output/user-before.txt"
pacman -U --noconfirm "$lite"
test ! -e "$entry"
test ! -e /usr/bin/niri-fx-session
test ! -e /usr/lib/niri-fx
cd "$work/user"
as_user /usr/bin/niri-fx --version
as_user /usr/bin/niri-fx profile --fragment-preset tear > "$output/profile.json"
as_user /usr/bin/niri-fx render --custom "$output/profile.json" > "$output/stock.kdl"
as_user /usr/bin/niri validate --config "$output/stock.kdl"
as_user /usr/bin/niri-fx preview --custom "$output/profile.json" --output "$work/user/studio.html"
desktop-file-validate /usr/share/applications/niri-fx-studio.desktop
config=$home/.config/niri/config.kdl
refuse as_user /usr/bin/niri-fx native adopt --config "$config"
grep -q 'Install the full niri-fx package' "$output/refusal.txt"
user_files | diff "$output/user-before.txt" -

# Without a real complete archive, a minimal stand-in still exercises the
# conflict in both directions. It is never mistaken for product evidence.
if [[ -z $complete ]]; then
    mkdir "$work/stand-in"
    cat > "$work/stand-in/PKGBUILD" <<'PKG'
pkgname=niri-fx-git
pkgver=0.1.r1.g1234567
pkgrel=1
pkgdesc='Conflict test stand-in'
arch=('any')
provides=("niri-fx=${pkgver%%.r*}")
conflicts=('niri-fx')
package() { install -Dm644 /dev/null "$pkgdir/usr/share/niri-fx-stand-in"; }
PKG
    chown -R nirifx-lite:nirifx-lite "$work/stand-in"
    (cd "$work/stand-in" && as_user makepkg --nodeps)
    complete=$(find "$work/stand-in" -name '*.pkg.tar*' -print -quit)
    stand_in=1
fi
refuse pacman -U --noconfirm "$complete"
grep -q 'conflict' "$output/refusal.txt"
replace_with "$complete"
refuse pacman -Q niri-fx-lite
if [[ -z ${stand_in:-} ]]; then
    test -f "$entry"
    as_user /usr/bin/niri-fx native adopt --config "$config" > "$output/adopt-plan.json"
    plan=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["plan_sha256"])' "$output/adopt-plan.json")
    as_user /usr/bin/niri-fx native adopt --config "$config" --apply --expect-plan "$plan" > "$output/adopted.json"
fi
user_files > "$output/user-complete.txt"
refuse pacman -U --noconfirm "$lite"
replace_with "$lite"
test ! -e "$entry"
as_user /usr/bin/niri-fx --version
# Switching must keep every user file, including an adopted session.
user_files | diff "$output/user-complete.txt" -
if [[ -z ${stand_in:-} ]]; then
    as_user /usr/bin/niri-fx native status > "$output/status-after-switch.json"
    refuse as_user /usr/bin/niri-fx native adopt
    grep -q 'Install the full niri-fx package' "$output/refusal.txt"
fi

pacman -R --noconfirm niri-fx-lite
test ! -e /usr/bin/niri-fx
user_files | diff "$output/user-complete.txt" -
stock_files | diff "$output/stock-before.txt" -
printf 'PASS niri-fx-lite: install, tools, %s switching and removal; user and stock Niri files unchanged.\n' \
    "$([[ -n ${stand_in:-} ]] && printf 'stand-in' || printf 'complete-package')"
