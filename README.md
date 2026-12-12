# Looks

Community looks for Cutefish: style values for the dock, its tooltips, the
menu bar panels, the Control Center and the OSD. A look is one JSON file and a
preview image, optionally with SVG icons for the Control Center, and no code.
The Customization app installs and applies them.

To write a look, read [AGENTS.md](AGENTS.md). `look.schema.json` has the same
rules for editors and generators. `examples/classic/look.json` lists every
value of the default look.

`index.json` lists every look. CI rebuilds it after each merge.

Scripts and documentation are under the BSD-3-Clause license; each look carries
its own license in its `look.json`.
