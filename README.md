# Wallpapers

Welcome to the wallpaper collection! You can suggest a wallpaper even if you have never used GitHub before.

Pictures are kept in `wallpapers/`. Their information files are stored separately in `metadata/`, using the same category and filename.

**A suggestion is not published right away.** A person on the project checks each wallpaper first. This helps us make sure it is suitable to share and that we have permission to use it.

## The simple version

```text
You send us a wallpaper
          ↓
We check the picture and its source
          ↓
We add it to the collection if it is suitable
```

## How to suggest a wallpaper

### Easiest: send us an issue

1. Choose **Issues**, then **Submit a wallpaper**.
2. Tell us the wallpaper's name, where you found it, and who made it. If you know the usage permission or license, include that too.
3. Create the issue, then attach the picture in a comment. You can usually drag the picture into the comment box.
4. A maintainer will review it. If we accept it, we will prepare and add it for you.

Please only send a picture you made yourself or have permission to share. Do not send private or sensitive pictures. Attaching a picture does not publish it automatically.

### Another way: make a pull request

If you are comfortable editing files on GitHub, you can send the picture and its information through a pull request. You do not need special access to this project: make a copy of the project on GitHub (a **fork**) and suggest your changes from that copy.

The [contributor guide](contribute/README.md) explains this option and the files to include.

## What happens after you send it?

An automatic check makes sure the file is a usable picture and that its basic information is included. Then a maintainer looks at the picture, checks where it came from and whether we have permission to share it, and decides whether to add it. The automatic check cannot make that decision for us.

Only a wallpaper reviewed and added by a maintainer becomes part of the collection. We may ask you for more information before deciding.

## For project maintainers

GitHub settings such as requiring a review before changes are added must be turned on in the repository settings. Setup advice and the full image requirements are in the [contributor guide](contribute/README.md).

## Adding an image from your computer

If you have a picture saved on your computer, the helper can put it in the right folder and prepare its information file. From the project folder, run:

```sh
python -m pip install Pillow==11.3.0
python scripts/validate_submission.py add
```

It will show picture files in the project folder as a numbered list. Choose a number, or type another file path and press **Tab** to complete it. Then choose a category and answer a few questions about the picture. The helper puts the clean image in `wallpapers/<category>/` and saves its information in `metadata/<category>/`. It then removes the original file you selected. **Make a copy first if you want to keep your original.** To check the prepared files, run `python scripts/validate_submission.py validate`.

## More information

- [Contributor guide](contribute/README.md)
- [Submit a wallpaper issue form](.github/ISSUE_TEMPLATE/wallpaper-submission.yml)
