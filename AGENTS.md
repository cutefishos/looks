# Writing a Cutefish look

This guide is for anyone writing a look, people and coding agents alike. It
lists everything a look can change today. `look.schema.json` holds the same
rules in machine-readable form, and CI checks every pull request against both.

## What a look is

A look is one `look.json` file of style values for the Cutefish shell, plus a
preview image. A look holds no code and no images other than the preview. The
Customization app installs a look from this repository and applies it at once,
with no relogin.

A look starts from the default look. Every key is optional, and a key you leave
out keeps the default value. So a look of three keys changes three things.

## What a look can change

Five shell components, each styled on its own:

| Component | What it is |
| --- | --- |
| `dock` | the dock |
| `dock_tooltip` | the name bubbles over dock icons |
| `menubar_panel` | the panels that open from the menu bar's status icons (Wi-Fi, Bluetooth, sound, battery) |
| `controlcenter` | the Control Center, its detail pages included |
| `osd` | the volume and brightness indicator |

Each component is an object:

```json
"osd": { "material": { ... }, "radius": 24, "shadow": 1.0 }
```

### `material`: the glass

| Key | Range | What it does |
| --- | --- | --- |
| `blur` | 0-8 | blur of what is behind the glass; 0 is clear, 8 fully frosted |
| `refraction` | 0-100 | how far the glass edge bends what is behind it; 0 is flat frosted glass |
| `chroma` | 0-0.1 | color fringe at the bent edge, as a fraction of the refraction |
| `saturation` | 0.5-2 | saturation of what shows through; 1 leaves it as it is |
| `rim` | 0-1 | bright reflection along the edge; 0 is none |
| `bevel` | 2-40 | width of the bent edge, in logical px |
| `tint_light` | color | color laid over the glass in light appearance |
| `tint_dark` | color | the same in dark appearance |

A color is `"#RRGGBB"`, `"#RRGGBBAA"` or `[r, g, b, a]` with components 0-1.
On every component except the dock, the tint alpha must be 0.3-1, so that text
stays readable.

The dock takes ramps along the user's Dock glass tint setting. `blur`,
`refraction` and `saturation` each take a number or `[clear, default, tinted]`,
and each tint takes one color or three. Its tint alpha may be 0-1.

### `radius` and `shadow`

| Component | `radius` | `shadow` |
| --- | --- | --- |
| `dock` | 0.1-0.5, a fraction of the dock's thickness; 0.5 gives fully round ends (default 0.33) | 0.05-1.5 (default 0.25) |
| `dock_tooltip` | 4-32 px (default 10) | not available |
| `menubar_panel` | 4-32 px (default 16) | not available |
| `controlcenter` | 4-32 px (default 16) | not available |
| `osd` | 4-32 px (default 18) | 0.05-1.5 (default 0.7) |

Inner corners follow the radius you set: rows and tiles keep one gap inside
it. You never set them yourself.

### Top-level members

| Key | Required | Rule |
| --- | --- | --- |
| `schema` | yes | `1` |
| `name` | yes | 1-48 characters, shown to users |
| `description` | no | up to 280 characters, one line |
| `version` | yes | `MAJOR.MINOR.PATCH`; raise it with every change |
| `license` | yes | `CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0`, `MIT` or `BSD-3-Clause` |

## What a look cannot change

These are deliberate. They keep every look working across Cutefish updates and
keep the layout aligned.

- **Layout, spacing and sizes**: paddings, row heights, bar heights, icon sizes.
- **Structure**: which modules the Control Center has, where the OSD appears.
- **Icons, fonts, sounds and images**, other than the preview.
- **Anything Settings already offers**: wallpaper, accent color, dark mode,
  icon theme, fonts, cursor, dock position and size. Those stay the user's.
- **Other surfaces**: windows, context menus, the app switcher, notifications,
  the lock screen.

When the user turns on Reduce Transparency, it wins over every `material` key.
Radius and shadow still apply.

More capabilities will be added here as Cutefish opens them up.
`look.schema.json` is always the current list.

## Making a look

1. Copy `examples/classic/look.json`. It has every key at its default value,
   so you can see what each number is today. Delete the keys you do not
   change.
2. Put it at `packs/<your GitHub login>/<name>/look.json`. `<name>` is
   `[A-Za-z0-9._-]` and becomes part of the look's id.
3. Check it: `python3 scripts/validate.py packs/<login>/<name>`. It needs only
   Python 3.
4. Try it on Cutefish. Copy the folder to
   `~/.local/share/cutefish/looks/<login>/<name>/` and apply it:
   ```sh
   busctl --user call org.cutefish.Services /org/cutefish/Services/Appearance \
       org.cutefish.Services.Appearance setLook s <login>/<name>
   ```
   After editing the file, reload it with the same command, using
   `reloadLook` with no arguments in place of `setLook s <login>/<name>`.
   Go back to the default look with `setLook s ""`.
5. Add the preview and open a pull request.

## The preview

`preview.png` shows users what they will get, so it must be honest.

- PNG, exactly 1280x800, at most 2 MiB.
- A real capture of the whole screen on Cutefish, with the look applied:
  - light appearance and the default wallpaper;
  - the dock visible and the Control Center open.
- If the screen is not 16:10, scale the whole capture to fit 1280x800 and
  center it on `#1C1C1D`. Never crop: the menu bar and the dock must both show.
- Nothing personal on screen. Close every window and dismiss notifications
  first. Blur what you cannot hide, such as the network name under Wi-Fi.
- No other edits: no text, frames, arrows or retouching.

## The pull request

- A pull request may only add or change folders under `packs/<your login>/`.
- One look per folder, and one or more looks per pull request.
- A folder holds `look.json`, `preview.png` and an optional `README.md`, and
  nothing else.
- CI runs the same checks as `scripts/validate.py`. A maintainer reviews the
  look and merges it. `index.json` is then rebuilt automatically; never edit
  it by hand.
