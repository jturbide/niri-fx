# Studio

Studio is where you choose, preview and apply effects. Open it from your application
launcher or with `niri-fx studio`. The
[online version](https://jturbide.github.io/niri-fx/studio/) has the same editor but
cannot change your desktop.

![Choosing a look, changing its actions and saving it](gifs/workflow-library.gif)

## Choose a look

A **look** is an effect for opening windows plus an effect for closing them.
**Looks** shows the recommended ones, and **See all 51 looks** shows the rest.
Point at a card to play it there. Selecting a look only previews it. **Surprise me** picks
one for you.

**Apply look** activates it. The summary beside the button says what will change and
whether it takes effect now or at the next login. **Undo last apply** goes back.

## Tune it

Three sliders sit under the preview:

- **Intensity** makes the effect stronger or weaker.
- **Speed** changes the opening and closing times together.
- **Glow color** appears for effects that glow, such as fire and holograms.

## Choose an effect for each action

**Customize** gives every action its own choice: open, close, resize, move, swap and
pointer wobble.

| Choice | Result |
| --- | --- |
| **Preserve** (**Don't change**) | Keep what your own Niri or shell config does |
| **NiriFX Style** | Use the effect you select |
| **Off** (**Turn off**) | No animation for that action |

Built-in looks only set open and close. Resize works in normal Niri once you choose a
style for it. Move, swap and pointer wobble can be previewed anywhere but need the
[NiriFX session](session.md) to run.

Some looks suggest parts that match them. **Add matching…** beside the look's name adds
them in one step, and Undo removes them.

**Tune** beside an action opens the **Detailed editor** with every option for that
effect. **Advanced controls** shows the less common ones. The
[settings reference](settings.md) explains each option. Undo and Redo keep your last
100 changes.

If a Fragments or Slices effect stutters, set **Drawing detail** to **Lighter** under
**Advanced controls**.

To compare two versions, choose **Pin A**, change something, then use **Show A/B**.

## Try dragging

**Try pointer wobble** and **Try fragment dragging** let you grab a sample window in
the preview. **Play drag demo** repeats the same movement so you can compare settings.
The preview uses the same motion as the real effect, but it is not a test of your
desktop's speed or input.

If your system asks for reduced motion, the preview skips these animations. That does
not change what you apply or export.

## Save and share

- **Save to My looks** keeps an editable copy. Saving does not apply it.
- **Download look** saves it as a JSON file. **Import preset** opens one.
- **Share settings** copies a link that opens the look in the online Studio. The
  settings are inside the link itself, so anyone who has it can read them.
- **Export stock Niri config** saves a `.kdl` file for normal Niri, without move, swap
  or drag effects.
- **Export NiriFX session config** includes them, and only works in the NiriFX session.

Looks saved in the installed app are stored in `~/.local/state/niri-fx`. Looks saved
online stay in that browser and disappear if you clear its data, so download the ones
you want to keep.

## From the online Studio to your desktop

1. In the online Studio, choose **Download look**.
2. [Install NiriFX](getting-started.md#install) if you have not yet.
3. Open the file and apply it:

```sh
niri-fx studio --custom ~/Downloads/nirifx-preset.json
```

Every example in the [gallery](https://jturbide.github.io/niri-fx/gallery/) also has a
**Try in Studio** link.

## Useful options

| Command | Use |
| --- | --- |
| `niri-fx studio --active` | Start from the look you are using now |
| `niri-fx studio --profile slow-burn` | Start from a built-in look |
| `niri-fx studio --config FILE` | Use a Niri config in another place |
| `niri-fx studio --browser` | Open in your normal browser |
| `niri-fx studio --no-browser` | Only print the address |
| `niri-fx preview --output studio.html` | Save an offline copy of Studio as one file |

Studio runs on your computer only and makes no network requests. It stops by itself
15 minutes after you close its window.
