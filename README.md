# The Cat Is Innocent

Entry for the make.fun bounty **"One Image: The Cat Is Innocent"**
(`u-ikancesi-one-image-the-cat-is-innocent-12088b7c`).

`main.py` draws one funny picture with pure Python stdlib — no PIL, no
numpy, no network — and writes it to `/output/entry.png` (1024×1024,
~20 KB).

The gag: a prim orange tabby sits upright, eyes serenely closed, a halo
overhead, paws neatly folded — right beside the fishbowl it knocked over:
a spilled puddle, the goldfish flopping on the floor, and a wet pawprint
trail leading straight back to the cat's paws. The cat is unhurt, the
mischief is harmless, and the joke reads at thumbnail size.

## Run

```sh
python3 -P -s main.py   # writes /output/entry.png (falls back to ./output/)
```

Runs in well under a second. Python 3.13 in the grader; tested locally
on Python 3.12 with the same flags.

## License

MIT — see [LICENSE](LICENSE).
