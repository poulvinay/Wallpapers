# Contributing wallpapers

The archive accepts reviewed pull requests. You can make one from a browser using GitHub's fork and upload interface; no Git installation or access to this repository is needed. A maintainer reviews the image, source, license, and automated checks before merging. A merge is the only way a submission becomes part of the archive.

If you cannot make a pull request, open a **Submit a wallpaper** issue and attach the image in the issue editor. Issues are suggestions, not uploads into the repository: a maintainer must download and inspect the attachment and create a reviewed pull request. Never send credentials or tokens.

## Submit with the GitHub website

1. Fork this repository.
2. In your fork, create `wallpapers/<category>/` and `metadata/<category>/` if needed. Use the same lowercase category name in both places, such as `nature` or `abstract`.
3. Choose **Add file → Upload files** and add the image under `wallpapers/` and its matching metadata JSON under `metadata/`.
4. Open a pull request back to this repository and complete the submission template.
5. Resolve review feedback. Automated checks validate image bytes and metadata; a passing check does not grant approval or publish the image.

## File layout and metadata

Each image goes in a category folder. Its information JSON goes in the matching category folder under `metadata/` and uses the same filename stem:

```text
wallpapers/nature/alpine-dawn.webp
metadata/nature/alpine-dawn.json
```

Use `.jpg`, `.jpeg`, `.png`, or `.webp` extensions. The decoded format must match the extension. Do not submit SVG, animated images, archives, executables, or other files under `wallpapers/`.

The JSON sidecar is a UTF-8 JSON file. The guided helper creates it for you. The title, category, tags, resolution, and permission confirmation are required; creator, license, source URL, description, and subcategory may be left blank when unknown.

```json
{
  "title": "Alpine dawn",
  "category": "nature",
  "subcategory": "mountains",
  "tags": ["mountains", "sunrise"],
  "resolution": "3840x2160",
  "source_url": "https://example.org/image",
  "creator": "Example Photographer",
  "license": "CC BY 4.0",
  "permission_to_redistribute": true,
  "description": "Sunrise over an alpine ridge."
}
```

`subcategory` is optional. Use `null` or an empty string if it does not apply. Leave unknown information blank rather than guessing. `permission_to_redistribute` must be `true`; do not claim permission or a license you do not have. Maintainers may ask for missing source or rights information before accepting a submission. The stated resolution must match the image dimensions.

## Image requirements

- Maximum file size: 20 MiB.
- Maximum dimensions: 40 million pixels total; each side must be at most 20,000 pixels.
- Valid, fully decodable, non-animated JPEG, PNG, or WebP only.
- Strip EXIF and other metadata by re-encoding before submission. Keep a clean, ordinary image file.
- Do not include duplicates. The checker detects identical files and flags visually similar candidates for human review.
- Do not include private, identifying, or confidential content unless you have a clear right and reason to publish it.

To add an image from your computer, run this from the repository root:

```sh
python -m pip install Pillow==11.3.0
python scripts/validate_submission.py add
```

The helper first shows image files in the repository folder; choose one from the list or type another file path and press Tab to complete it. It then asks you to choose or create a category, enter the image details, and confirm you have permission to share it. Only the title is required among the details; leave unknown information blank instead of guessing. It re-encodes the image to remove metadata, puts it in `wallpapers/<category>/`, and creates the matching JSON file in `metadata/<category>/`. It then removes the original file you selected; make a copy first if you want to keep it. It does not establish copyright, consent, or safety; review the output yourself. Run `python scripts/validate_submission.py validate` to check your files before submitting.

## Review and publication

The pull request check is read-only and runs the validator from the target branch against the submitted tree. It has no repository secrets and cannot publish or push changes. Maintainers review rights, image content, metadata, category, and any similarity warnings. Only a maintainer-approved pull request merged to the protected default branch is published. Issue attachments are handled manually and never fetched by automation.

Maintainers should enable branch protection or a ruleset requiring a pull request, at least one approval, and the **Validate wallpaper submission** status check; dismiss stale approvals, require conversation resolution, and block force pushes and branch deletion. Set workflow token permissions to read-only by default, restrict allowed Actions, require approval for first-time fork workflows, and enable secret scanning, push protection, and Dependabot where available. These repository settings must be enabled by an owner; files in this repository cannot enforce account settings. For copyright or privacy concerns, contact the repository owner through GitHub.
