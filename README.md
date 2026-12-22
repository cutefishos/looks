# Looks

Community looks for Cutefish: style values for the dock, its tooltips, the
menu bar panels, the Control Center and the OSD. A look is one JSON file and a
preview image, optionally with SVG icons for the Control Center, and no code.
The Customization app installs and applies them.

## Installing manually

Until the Customization app is released, install a look into
`~/.local/share/cutefish/looks/<author>/<name>/` and apply it over D-Bus.
For example, to install and apply `gnugomez/lens`:

```sh
mkdir -p ~/.local/share/cutefish/looks/gnugomez/lens && \
curl -fsSL https://raw.githubusercontent.com/cutefishos/looks/main/packs/gnugomez/lens/look.json \
  -o ~/.local/share/cutefish/looks/gnugomez/lens/look.json && \
busctl --user call org.cutefish.Services /org/cutefish/Services/Appearance \
  org.cutefish.Services.Appearance setLook s gnugomez/lens
```

If a look also includes an `icons/` folder, copy that folder into the same
directory. To reload the active look after updating its `look.json`:

```sh
busctl --user call org.cutefish.Services /org/cutefish/Services/Appearance \
  org.cutefish.Services.Appearance reloadLook
```

To return to the default look:

```sh
busctl --user call org.cutefish.Services /org/cutefish/Services/Appearance \
  org.cutefish.Services.Appearance setLook s ""
```

## Writing a look

To write a look, read [AGENTS.md](AGENTS.md). `look.schema.json` has the same
rules for editors and generators. `examples/classic/look.json` lists every
value of the default look.

`index.json` lists every look. CI rebuilds it after each merge.

Scripts and documentation are under the BSD-3-Clause license; each look carries
its own license in its `look.json`.
