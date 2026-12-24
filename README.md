# airscrobble.com

The website for [AirScrobble](https://apps.apple.com/us/app/airscrobble/id1618366994), built with Jekyll and served by GitHub Pages.

## Editing

- **Home page copy**: `_data/home.yml` (story cards) and `index.html` (hero, closer).
- **Hero devices**: `assets/site/hero-ipad.webp` and `assets/site/hero-iphone.webp`. To swap one, replace the file with a transparent image cropped tight to the device, and update its `width` and `height` in `_includes/home.html`.
- **Hero objects**: `assets/site/objects/`, rendered by `_tools/hero-objects.py` (Blender). Edit the script to change a colour, shape or angle.
- **Artwork**: `_includes/art.html` draws the placeholders for illustrations and 3D renders; swap each one for an `<img>` when the art exists.
- **Site settings**: `_config.yml` (App Store link, contact, socials).
- **Subpages**: `_pages/` (What's New, Press Kit, FAQ, Blog index, Privacy Policy, Terms).
- **FAQ questions**: `_data/faq.yml`.
- **Blog posts**: add Markdown files to `_posts/` named `YYYY-MM-DD-title.md` with `title`, `description` and an optional `image` in the front matter.
- **Styles and script**: `assets/css/site.css` and `assets/js/site.js`, plain CSS and JS with no build step. The red look is the `theme-red` class on `<html>` in `_layouts/default.html`.
- **Images**: web-optimised images live in `assets/site/`, including the WebP copies the changelog uses; the full-size originals are in `assets/updates/`.

## Local preview

Ruby 3.4+ can't install the `github-pages` gem, so `.mainframe/Gemfile` pins the same Jekyll version for local previews:

```sh
BUNDLE_GEMFILE=.mainframe/Gemfile BUNDLE_PATH=vendor bundle install
BUNDLE_GEMFILE=.mainframe/Gemfile BUNDLE_PATH=vendor bundle exec jekyll serve
```
