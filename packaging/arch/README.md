# Arch packaging

For maintainers. To install NiriFX, see
[Getting started](../../docs/getting-started.md#arch-linux-and-cachyos).

| Recipe | Builds | Includes the session |
| --- | --- | --- |
| `niri-fx/` | A release tag | Yes |
| `niri-fx-git/` | `main` | Yes |
| `niri-fx-lite/` | A release tag | No |

`niri-fx-lite` is a separate recipe so that its users do not compile a compositor. It must
conflict with `niri-fx` and must not provide it. Keep the login entry in `niri-fx`, or people
who set up the session lose it on update. Stock Niri always stays installed.

The packaging files are 0BSD; see each recipe's `LICENSE` and `REUSE.toml`.

## Check a recipe

Work on a copy, so that sources and build files stay out of the repository:

```sh
mkdir -p artifacts/arch-package/review
cp packaging/arch/niri-fx/{PKGBUILD,.SRCINFO,README.Arch,niri-fx-studio.desktop,niri-fx-packaged.desktop,LICENSE,REUSE.toml} \
  artifacts/arch-package/review/
cd artifacts/arch-package/review
makepkg --verifysource
makepkg --printsrcinfo | diff -u .SRCINFO -
namcap PKGBUILD
makepkg --cleanbuild
namcap niri-fx-*.pkg.tar.zst
```

Do the same for the other two. `niri-fx-lite` has no `niri-fx-packaged.desktop`. Check
`.SRCINFO` before building, because the development recipe updates its version. Then, from the
repository root, check the archive without installing it:

```sh
python3 scripts/check-arch-package.py \
  artifacts/arch-package/review/niri-fx-VERSION-RELEASE-x86_64.pkg.tar.zst
```

It checks files, links, licenses, hashes and that the packaged commands run. `makepkg` does not
verify the signature of a Git tag, so verify the release tag yourself.

Namcap cannot see every dependency that is loaded at run time. Read its warnings, and treat its
errors as blocking.

## Test the installation

The **Arch package** workflow builds and installs the packages in clean Arch containers, with
two test users. A release builds all three. Other pull requests build only what they can
affect, and leave out `niri-fx-git` if its recipe did not change, because it compiles the same
compositor as `niri-fx`. It is built after the merge instead.

The workflow replaces the release tag with the commit under test. These scripts refuse to run
outside a container; never bypass that on a real system.

| Script | Tests |
| --- | --- |
| `scripts/test-arch-package.sh` | Build, install, set up, update, go back and remove |
| `scripts/test-arch-session-package.sh` | An update between two existing archives, without compiling |
| `scripts/test-arch-session-dependencies.sh` | Missing Python or libraries, and recovery |
| `scripts/test-arch-lite-package.sh` | The light package, and switching to and from the full one |

```sh
# As root, in a disposable Arch container:
NIRIFX_ARCH_PACKAGE_CONTAINER=1 bash scripts/test-arch-session-package.sh \
  /evidence/update /fixtures/old.pkg.tar.zst /fixtures/new.pkg.tar.zst
```

| Variable | Effect |
| --- | --- |
| `NIRIFX_ARCH_PREVIOUS_SESSION_ARCHIVE` | Also test an update from this archive |
| `NIRIFX_ARCH_SESSION_DEPENDENCIES=1` | Also run the dependency tests |
| `NIRIFX_ARCH_COMPLETE_ARCHIVE` | Test the light package against a real full archive |

Reinstalling the same archive does not test an update. No graphical session starts, so these
tests say nothing about [real logins](../../docs/development/validation.md#not-tested-yet).

## Build notes

The build downloads its Cargo dependencies in `prepare()`, then compiles offline. It strips the
compositor before recording its hash, so `makepkg` stripping and debug splitting are off.
`makepkg`'s LTO flags are off too, because GCC's LTO objects do not link with Rust. Rust's own
thin LTO stays on.

To build from sources and a Cargo cache you already prepared, pass `--prepared-source`,
`--cargo-home` and `--output` to `scripts/build-nirifx-session.py`.

## Publish an update

1. Verify the signed release tag, or for `niri-fx-git` the tested commit.
2. Set `pkgver` and reset `pkgrel`. For a packaging-only change, raise `pkgrel` instead.
3. Refresh the checksums of local files and regenerate `.SRCINFO`.
4. Pass the build, archive and installation tests, including an update from the published
   package.
5. Copy only the recipe, `.SRCINFO`, desktop entries, `README.Arch`, `LICENSE` and
   `REUSE.toml` to the AUR repository. Commit, check the signature, push, and confirm the
   published commit.

Installing a package must never change user settings, turn on effects or restart a compositor.
