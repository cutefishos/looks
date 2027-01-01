# Writing a Cutefish look

This guide is for anyone writing a look, people and coding agents alike. It
lists everything a look can change today. `look.schema.json` holds the same
rules in machine-readable form, and CI checks every pull request against both.

## What a look is

A look is one `look.json` file of style values for the Cutefish shell, plus a
preview image. It may also bring a folder of SVG icons for the Control Center.
A look holds no code and no other images. The Customization app installs a
look from this repository and applies it at once, with no relogin.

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
"osd": { "material": { ... }, "radius": 24, "shadow": 1.0, "presence": { ... } }
```

The Control Center and the OSD have a few keys of their own, described
further down.

### `material`: the glass

| Key | Range | What it does |
| --- | --- | --- |
| `blur` | 0-8 | blur of what is behind the glass; 0 is clear, 8 fully frosted |
| `refraction` | 0-100 | how far the glass edge bends what is behind it; 0 is flat frosted glass |
| `chroma` | 0-0.1 | color fringe at the bent edge, as a fraction of the refraction |
| `saturation` | 0.5-2 | saturation of what shows through; 1 leaves it as it is |
| `rim` | 0-1 | bright reflection along the edge; 0 is none |
| `rim_style` | `"line"` or `"reflection"` | what the lit edge shows when `rim` is above 0: `line` is a plain bright line, `reflection` mirrors what lies past the opposite edge of the glass (default `line`) |
| `bevel` | 2-40 | width of the bent edge, in logical px |
| `depth` | 0-64 | how deep the bent edge is, in logical px; a deeper edge bends more. Left out, it follows `bevel` (bevel × 16 / 14) |
| `profile` | 1.5-6 | how the bent edge rolls over: low is a soft, even curve, high a flat top with a tight turn at the edge (default 2.5) |
| `tint_light` | color | color laid over the glass in light appearance |
| `tint_dark` | color | the same in dark appearance |

A color is `"#RRGGBB"`, `"#RRGGBBAA"` or `[r, g, b, a]` with components 0-1.
On every component except the dock, the tint alpha must be 0.3-1, so that text
stays readable. The one exception is the Control Center's `module` glass when
its `appearance` is `dark` (see below).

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

### `presence`: how the glass comes and goes

Only on `controlcenter` and `osd`. By default they show and hide at once. With
a `presence`, the glass comes in when the component opens and goes out when it
closes, and the window stays on screen until the glass has gone.

```json
"controlcenter": {
  "presence": {
    "open": { "stiffness": 24, "duration": 400 },
    "close": { "stiffness": 30, "duration": 300 },
    "lens": 1, "tint": 2, "rim": [2, 1.5], "swell": 0.01, "rise": 1
  }
}
```

One spring drives each way. It starts still, never overshoots and runs from
nothing to whole glass on opening, and back on closing. `open` and `close` are
required, each with both of its keys:

| Key | Range | What it does |
| --- | --- | --- |
| `stiffness` | 1-100 | how fast the spring moves; higher starts quicker and settles sooner |
| `duration` | 50-2000 | how long the animation runs, in milliseconds; the spring is fitted to end exactly then |

Each part of the glass follows the spring by its own curve. These keys are
optional:

| Key | Range | What it does |
| --- | --- | --- |
| `lens` | 0.25-4 | how the bent edge follows the spring: 1 follows it evenly, higher comes in later and goes out sooner (default 1). The edge narrows to a thin line as it goes |
| `tint` | 0.25-4 | the same for the tint and saturation (default 1) |
| `rim` | 0.25-4 | the same for the edge reflection; a number, or `[open, close]` for a different value each way (default 1) |
| `swell` | -0.2-0.2 | how much larger the content is when it starts, as a fraction of its size; it settles to its own size. Negative starts smaller (default 0) |
| `rise` | -32-32 | how far above its place the content starts, in logical px; it settles into place. Negative starts below (default 0) |

Three things are fixed. The blur switches at once: it is there from the first
frame of opening and gone from the first frame of closing. The content fades
evenly with the spring. `swell` and `rise` move the content only; the glass
keeps its place and size. The one exception is a Control Center with separate
modules (see below): there each module's glass swells and rises with its
content.

A component asked for again while it closes turns back from where it is.

`examples/classic/look.json` has no `presence`, because the default look has
none. Leave it out to keep showing and hiding at once.

### The Control Center's modules, pages, knobs, colors and icons

Only on `controlcenter`. These keys change how the Control Center is drawn. It
keeps the same modules, and they do the same things.

| Key | Values | What it does |
| --- | --- | --- |
| `modules` | `"grouped"` or `"separate"` | `grouped` draws the modules as tiles on one panel of glass. `separate` makes each module its own piece of glass (default `grouped`) |
| `details` | `"slide"` or `"from_module"` | how a module's detail page comes in. `slide` slides it in from the side. `from_module` grows it out of the module that opened it, and back into it (default `slide`) |
| `knob` | `"solid"` or `"lens"` | a slider's knob while it is held. `lens` lifts it into a clear lens that bends the track under it, here and in the menu bar's sound panel (default `solid`) |
| `appearance` | `"follow"` or `"dark"` | the colors the Control Center wears. `follow` is the user's light or dark appearance. `dark` keeps its glass dark and its text and icons white in both (default `follow`) |
| `icons` | `"theme"` or `"pack"` | where the modules' artwork comes from. `theme` is the built-in artwork. `pack` reads the look's own `icons/` folder (default `theme`) |
| `module_on` | `"accent"` or `"white"` | how what is switched on is lit: a module's disc, the chosen row of a detail page and the fill of a slider's line. `accent` is the accent color with a white icon. `white` is white with the icon in the accent color (default `accent`) |
| `module` | a `material` object | the glass of each module when `modules` is `separate` |
| `media` | a `material` object | the glass of the separate media module, laid over `module` |
| `module_radius` | 4-32 px | corner radius of the separate modules that are neither pills nor circles. Left out, they take the component's `radius` |
| `media_radius` | 4-32 px | corner radius of the separate media module. Left out, it takes `module_radius` |
| `module_shadow` | 0.05-1.5 | how strong the soft shadow around each separate module is. It is painted in the room `frost` gives the modules, so it needs a `frost` with a `spread`. Left out, they cast none |
| `frost` | an object | a blurred field behind separate modules |
| `colors_light` | an object | the Control Center's own colors in light appearance |
| `colors_dark` | an object | the same in dark appearance, and in both when `appearance` is `dark` |

With `"modules": "separate"` the modules sit on a grid four cells wide. Wi-Fi
and Bluetooth are pills beside a square media module. The sliders come next.
Dark Mode, Do Not Disturb, Camera and Microphone are a row of circles that
show only their icon. Pills and circles are always fully round. The other
modules take the component's `radius`, or `module_radius` when you set it; the
media module takes `media_radius` when you set that. A module is never rounder
than half its height. There is no panel behind the modules.

Separate modules are drawn at their own sizes, which a look does not set. A
pill has a large disc with its icon, then its title over its status; a long
title takes a second line. A slider module is one cell high: its title over a
thin line with an icon at each end, and a small knob that shows only under the
pointer. The media module keeps its cover in a corner that follows
`media_radius`. Applications using the camera or the microphone show as a
small capsule over the modules. The modules keep 16 px to the screen's edge
and to the menu bar. A detail page is as wide as the grid, its link to the
settings ends in an ellipsis, and its slider is the same thin line with the
knob always shown.

```json
"controlcenter": {
  "modules": "separate",
  "details": "from_module",
  "knob": "lens",
  "module": { "blur": 2, "refraction": 40, "rim": 1, "rim_style": "reflection" },
  "module_radius": 20,
  "media_radius": 24,
  "frost": { "blur": 1.5, "spread": 120, "shade": 0.05 }
}
```

`module` takes the same keys as `material`, with the same ranges. A key you
leave out keeps the value of this component's `material`, so with no `module`
the modules wear the Control Center's own glass. Text sits on the modules, so
the tint alpha must be 0.3-1 here too, unless `appearance` is `dark`. The text
and icons keep the colors of the user's light or dark appearance, unless
`appearance` is `dark`. `material` is still the glass of a detail page. One blur is shared: with separate modules, the blur behind the modules
and behind a detail page is `module`'s `blur`.

`media` takes the same keys again, for the media module alone. A key you leave
out keeps the value of `module`. The media module is the largest, so it can
take a wider `bevel` and a longer `refraction` than a pill can. Whatever the
material, a module's lens stays within the module: its `bevel` is at most half
the module's smaller side, and its `refraction` at most nine tenths of it. So
the same `module` glass works on a 64 px pill and on the small capsule.

With `"module_on": "white"` a switched-on pill has a white disc with its icon
in the accent color, and a switched-on circle is all white with a dark icon.
The chosen row of a detail page and the fill of a slider's line are white too.
The menu bar's own panels keep the accent color. `module_on` works with
grouped modules as well.

`colors_light` and `colors_dark` set the colors that are not glass. Every key
is optional, and one you leave out keeps the default look's color for that
appearance. Each is a color: `"#RRGGBB"`, `"#RRGGBBAA"` or `[r, g, b, a]`.

| Key | What it colors | Left out |
| --- | --- | --- |
| `ink` | text and icons of a separate module | the appearance's text color |
| `fill` | the disc of a separate module that is off, and the media module's empty cover | the disc of a grouped tile |
| `fill_pressed` | the same disc while it is pressed | the pressed disc of a grouped tile |
| `chevron` | the chevron a separate module shows under the pointer | the secondary text color |
| `track` | the unfilled part of a slider's thin line | the default slider's track |
| `knob` | the knob on a slider's thin line | the default slider's knob |
| `knob_shadow` | the shadow under that knob | the default slider's knob shadow |
| `on_pressed` | with `"module_on": "white"`, the white disc while it is pressed | a light gray |
| `on_glyph` | with `"module_on": "white"`, the icon on a switched-on circle | the light appearance's text color |

`ink`, `fill`, `fill_pressed` and `chevron` do nothing while `modules` is
`grouped`. The thin line is the slider of separate modules, of their detail
pages and of the menu bar's sound panel. The line's fill is the accent color,
or white with `"module_on": "white"`. With `"appearance": "dark"` the Control
Center wears `colors_dark` in both appearances; the menu bar's sound panel
still follows the appearance, so give `track`, `knob` and `knob_shadow` in
`colors_light` too if you change them.

```json
"controlcenter": {
  "modules": "separate",
  "colors_dark": { "ink": "#FFFFFFF2", "fill": "#FFFFFF29", "knob": "#EDEDF0" },
  "colors_light": { "knob": "#EDEDF0" }
}
```

`frost` blurs what is behind the modules in one field that fades out around
them. All of its keys are optional:

| Key | Range | What it does |
| --- | --- | --- |
| `spread` | 0-240 | how far the frost reaches past the modules before it has faded out, in logical px. Left out or 0, there is no frost |
| `blur` | 0-8 | blur of the frost. Left out, the frost has the modules' blur |
| `shade` | 0-0.5 | how much the frost darkens what is behind it; 0 is none (default 0) |

The frost stops at the screen's edges and reaches up behind the menu bar. A
click on the frost, beside the modules, closes the Control Center. `frost` and
`module` do nothing while `modules` is `grouped`.

With `"details": "from_module"` the other modules fade out where they are
while the page grows. It works with grouped and with separate modules. With
separate modules the module's glass turns into the page's glass on the way.

With a `presence`, separate modules come and go each in its own glass, and the
frost switches at once with the blur.

With `"appearance": "dark"` the Control Center looks the same in light and
dark appearance: its modules and detail pages wear dark glass, with white text
and icons. The accent color stays the user's. In both appearances its
`material` and `module` then use `tint_dark`, and `tint_light` is not used.
White text reads on clear glass, so `module`'s tint alpha may then be 0-1.
`material`'s stays 0.3-1, because a detail page is all text. A `frost` with
some `shade` keeps white text readable over a white window. The menu bar's own
panels are not part of the Control Center and still follow the appearance.

`examples/classic/look.json` has `modules`, `details`, `knob`, `appearance`
`icons` and `module_on` at their defaults. It leaves out `module`, `media`,
`module_radius`, `media_radius`, `module_shadow` and `frost`, because the
default look has no separate modules, and `colors_light` and `colors_dark`, because the default
colors follow the appearance.

### The Control Center's icons

With `"icons": "pack"` on `controlcenter`, the look brings its own artwork in
an `icons/` folder beside `look.json`. Each file stands in for the built-in
icon of the same name. An icon you leave out stays the built-in one, so a pack
can bring one icon or all of them.

Most icons come in two variants, and the shell picks one by the surface the
icon is drawn on. Bring both, or the missing variant stays built in:

- `icons/light/<name>.svg` is drawn on light surfaces. Draw it dark.
- `icons/dark/<name>.svg` is drawn on dark surfaces and on a switched-on
  module's accent plate. Draw it white.

The shell does not recolor these files. It draws them as they are, small: 14
to 21 px, and `media-cover` at 36 or 44 px.

| `<name>` | Where it shows |
| --- | --- |
| `network-wireless` | the Wi-Fi module. Only used when both variants are there; otherwise the icon theme's Wi-Fi glyph stays |
| `bluetooth-symbolic` | the Bluetooth module |
| `dark-mode` | the Dark Mode module |
| `do-not-disturb` | the Do Not Disturb module |
| `camera`, `microphone` | the Camera and Microphone modules. With the OSD at `bar_item`, `light/microphone` is also its microphone icon |
| `brightness` | the Display slider. Only the `light` variant is used: it sits on the slider's white fill |
| `audio-volume-muted-symbolic`, `audio-volume-low-symbolic`, `audio-volume-medium-symbolic`, `audio-volume-high-symbolic` | the Sound slider, here and in the menu bar's sound panel, by volume. Only the `light` variant is used |
| `media-cover` | the media module when there is no cover art |
| `media-skip-backward-symbolic`, `media-playback-start-symbolic`, `media-playback-pause-symbolic`, `media-skip-forward-symbolic` | the media module's buttons |

Three icons have one file for both surfaces, directly in `icons/`. The shell
tints them itself, so only their shape matters:

| File | Where it shows |
| --- | --- |
| `icons/power-profile-power-saver.svg`, `icons/power-profile-balanced.svg`, `icons/power-profile-performance.svg` | the power modes in the menu bar's battery panel |

Rules for the files, which CI checks:

- Only `.svg` files, only with the names above, and only in `icons/`,
  `icons/light/` and `icons/dark/`. At most 64 KiB each. No links.
- Plain drawing only. Allowed elements: `svg`, `g`, `defs`, `title`, `desc`,
  `path`, `rect`, `circle`, `ellipse`, `line`, `polyline`, `polygon`,
  `linearGradient`, `radialGradient`, `stop`, `clipPath`, `mask`, `use`.
- No scripts, `<style>`, text, embedded images or event attributes. No
  `DOCTYPE`. References (`href`, `url(...)`) may only point inside the same
  file.
- Draw your own icons, or use ones whose license lets you share them under
  your look's license. Do not copy another system's icons.
- The folder needs `"icons": "pack"`, and `"icons": "pack"` needs the folder.

The icon theme the user picks in Settings is not affected. Icons outside the
Control Center and the panels above cannot be changed.

### Where the OSD shows

Only on `osd`.

| Key | Values | What it does |
| --- | --- | --- |
| `position` | `"top"` or `"bar_item"` | `top` shows the indicator at the top of the screen, centered under the menu bar. `bar_item` hangs it under the menu bar item the level belongs to (default `top`) |

With `"position": "bar_item"` the indicator is a slider module of the Control
Center, shown on its own:

- The volume hangs under the Sound item, centered on it. Without a Sound item
  in the menu bar, and for brightness, keyboard brightness and the microphone,
  it hangs under the Control Center item. The item is lit meanwhile.
- It shows the level's name over a slider. The slider sets the level. A row of
  dots under it marks where each key press lands. The knob shows only under
  the pointer, and the indicator stays open while the pointer is over it.
- If the Control Center is open, the keys move its sliders and no indicator
  shows. The same goes for the volume while the menu bar's sound panel is
  open.
- Over a full-screen window it is centered where the menu bar would be.

Its glass is then the Control Center's `module` glass, with `osd`'s own
`material` keys laid over it: set none to match the modules exactly. Its corner
is `osd`'s `radius` when set, else the modules' (`module_radius`, else the
Control Center's `radius`). It follows the Control Center's `appearance`,
`icons`, `knob` and `module_on`. Like the modules it casts no
shadow unless the look asks for one: set `shadow` for that. `presence` works as
at the top.

While the Control Center's `modules` is `separate`, the indicator is laid out
as one of its slider modules: one cell high and as wide as the grid, the name
over a thin line with the level's low and high icon at its ends, and the
volume named after its output. Its glass then follows its content as it comes
and goes: a `presence` with a negative `swell` makes both a little smaller.

`examples/classic/look.json` has `position` at `top`.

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
- **Structure**: which modules the Control Center has and what they do.
  `modules` changes how the modules are drawn, not which ones there are.
- **Icons** other than the Control Center's listed above, **fonts, sounds and
  images**, other than the preview.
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
   change. It leaves out `presence`, `module`, `media`, `module_radius`,
   `media_radius`, `module_shadow` and `frost`, which are off by default.
2. Put it at `packs/<your GitHub login>/<name>/look.json`. `<name>` is
   `[A-Za-z0-9._-]` and becomes part of the look's id.
3. Check it: `python3 scripts/validate.py packs/<login>/<name>`. It needs only
   Python 3.
4. Try it on Cutefish. Copy the folder, with its `icons/` if it has one, to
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
- A folder holds `look.json`, `preview.png`, an optional `README.md` and an
  optional `icons/` folder, and nothing else.
- CI runs the same checks as `scripts/validate.py`. A maintainer reviews the
  look and merges it. `index.json` is then rebuilt automatically; never edit
  it by hand.
