# LinkedIn Carousel Kit

[**Download v1.1.0 (ZIP)**](https://github.com/dawid-ai/dawids-shares/releases/download/linkedin-carousel-v1.1.0/LinkedIn-audit-kit.zip) · [Quick start](START-HERE.txt)

![Example carousel with four slides generated from synthetic data](preview.jpg)

## Make your first carousel

1. Export an Excel workbook from [your LinkedIn content analytics](https://www.linkedin.com/analytics/creator/content/). Use the English personal analytics format.
2. Extract the kit. Open the folder containing `audit.py` and create a folder named `input` inside it. Put the original `AggregateAnalytics_*.xlsx` file there.
3. Open a terminal in the folder containing `audit.py`. With Python 3.10 or newer installed, run the following commands. Replace the name, color and title with your own.

```sh
python -m pip install -r requirements.txt
python audit.py input --brand "Your Name" --accent "#45E5FF" --headline "My year on LinkedIn"
```

On Windows you can use `py` in place of `python`. On macOS and Linux try `python3`. Use a virtual environment if your installation requires one.

Open `results/carousel.pdf`. The file `results/slides.zip` contains separate 2160 × 2700 images. Check `results/report.html` and `results/audit.json` for the underlying numbers. Use `--out another-folder` to keep a second version.

## Build from your own findings

The starter generator works without AI. For a custom carousel, give your agent the instructions and reviewed data in a separate workspace. The [blank canvas helper](deck.py) accepts any sequence of images or hand-built layouts and exports a PDF and individual PNGs. Your findings determine the story, charts, branding and number of pages.

## Optional features

- Add non-overlapping monthly exports from the same account alongside the overall export. Monthly rankings may uncover more posts. Counts are minimums, and missing impressions can affect medians.
- For aggregate inbox statistics, add your own official `messages.csv` to `input` and append `--owner "Your Exact Name"` to the command. The name must match the FROM column. You can skip this entirely.
- For more creative control, the kit includes [Codex instructions](AGENTS.md), [Claude Code instructions](CLAUDE.md) and a [skill](SKILL.md). Work from a reviewed copy of aggregate results in a separate folder. Keep raw exports out of AI conversations.

The generator processes files locally. Review all output before sharing. Never commit private inputs or include them in a bug report.
