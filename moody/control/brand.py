# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A brand's public identity read from its website's address: the reading of the address, the answers, and the files.

The agent's `brand_kit` (`Agent.tool_brand_kit`) takes whatever a person
pastes for their site ("acme.com", "https://www.acme.com/pricing?x=1") and
reads the brand behind it through two of treg's catalog tools: brand.dev's
simplified brand (`SIMPLIFIED`: the name, a palette, logos and icons in light
and dark, and backdrops) and its style guide (`STYLEGUIDE`: the colors a site
uses for its accent, background, and text, and the fonts of its headings and
body). The control plane never fetches the address the person gave: it reduces
it to a bare hostname (`domain_of`), which is the only thing that leaves it,
as the `domain` input of both calls, and treg asks the provider.

`domain_of` takes an `http` or `https` address, or a bare name, and keeps its
host: lowercased, without a trailing dot or a leading `www.`, in its ASCII
(IDNA) form. It refuses, in words the agent can pass on, an address with a
user or password in it, an IP address, `localhost`, a name of one label, a
name under a suffix that is never public (`PRIVATE_SUFFIXES`: `.local`,
`.internal`, `.test`, and the like), and a name over `NAME_MOST` characters.
A subdomain is kept as it is: telling a registrable domain from a subdomain
needs the public suffix list, which the control plane does not carry, and the
provider reads a brand's subdomain as the brand.

The answers are outside content, read tolerantly (`kit_from`): every string is
cut to a bound and stripped of control characters, every color must be a hex
color, and anything else of the answer is dropped, so what reaches the model
and the project is small and of a known shape, never instructions. The
style guide gives roles to the palette's colors (`accent`, `background`,
`text`) and the fonts' families and weights; where it fails the kit has no
fonts and its colors no roles.

The files are downloaded only from the provider's media host
(`MEDIA_HOSTS`), over HTTPS, following no redirect to another host
(`treg.Treg.download` with `hosts`), at most `FILE_MOST_BYTES` each, and at
most `LOGOS_MOST` logos and icons and `BACKDROPS_MOST` backdrops; an address
on any other host is skipped unfetched. A file is kept only as what its bytes
are (`image_type`): a PNG, JPEG, GIF, WebP, or AVIF by its signature, or an
SVG that holds nothing that runs or loads (`svg_is_inert`). The library keeps
SVG pictures as it keeps any picture, and serves them through signed Storage
links a person can open as a page of their own, where an SVG's script would
run, so an SVG with a script, an event handler, a foreign object, a link, an
animation that may rewrite one, an external reference, or a document type is
skipped with a note, never rewritten: no rasterizer is on the control plane's
image, and an SVG kept as the provider made it stays the logo.
"""

from __future__ import annotations

import ipaddress
import re
import unicodedata
import xml.etree.ElementTree as ElementTree
from typing import Any
from urllib.parse import urlsplit

# The catalog tools the kit is read from, each a `GET` of `domain`
SIMPLIFIED = "branddev.brand.retrieve-simplified"
STYLEGUIDE = "branddev.brand.styleguide"
# The most either call may spend, in dollars: each costs about $0.025
CALL_MOST_USD = 0.1
# The hosts a kit's files are downloaded from, and how many and how large
MEDIA_HOSTS = frozenset({"media.brand.dev"})
FILE_MOST_BYTES = 5 * 1024 * 1024
LOGOS_MOST = 6
BACKDROPS_MOST = 3
# The most of a pasted address read, and of a hostname (RFC 1035's 253 characters)
ADDRESS_MOST = 2048
NAME_MOST = 253
# Suffixes no public site is under: RFC 6761's and 6762's, RFC 8375's, ICANN's private-use `.internal`, and the
# names networks give themselves
PRIVATE_SUFFIXES = (
    "localhost", "local", "localdomain", "internal", "intranet", "lan", "home", "corp", "private", "test", "example",
    "invalid", "onion", "arpa", "home.arpa",
)
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*://", re.IGNORECASE)
HEX = re.compile(r"#?([0-9a-fA-F]{6}|[0-9a-fA-F]{3}|[0-9a-fA-F]{8})")
# The bounds on what of an answer is kept: a title, a color's name, a font's family, and how many colors
TITLE_MOST = 120
NAME_MOST_CHARACTERS = 60
COLORS_MOST = 12
# The roles a style guide's colors have, and its fonts' groups as the kit names them
ROLES = ("accent", "background", "text")
FONT_GROUPS = {"headings": "headings", "p": "body", "body": "body"}
# What a picture's bytes begin with, by its media type; WebP and AVIF are checked further in `image_type`
SIGNATURES = {b"\x89PNG\r\n\x1a\n": "image/png", b"\xff\xd8\xff": "image/jpeg", b"GIF87a": "image/gif", b"GIF89a": "image/gif"}
# Elements an inert SVG never holds: what runs, embeds a document, links, or animates (which can rewrite a link)
SVG_ACTIVE = frozenset({
    "script", "foreignobject", "iframe", "object", "embed", "a", "set", "animate", "animatemotion", "animatetransform",
    "handler", "listener", "audio", "video",
})
# What an inert SVG's references may be: a place in itself, or a picture inside it
SVG_REFERENCES = ("#", "data:image/png", "data:image/jpeg", "data:image/gif", "data:image/webp")
# Words no inert SVG holds anywhere, a style sheet's included
SVG_WORDS = (b"<!doctype", b"<!entity", b"javascript:", b"@import", b"<?xml-stylesheet")


class NotADomain(ValueError):
    """An address that is not a public website's, with why in words the person can read."""


def domain_of(given: str) -> str:
    """The bare public hostname of what a person pasted for their site, as the module docblock says.

    Raises:
        NotADomain: for anything that names no public website.
    """
    text = "".join(given.split())
    if not text:
        raise NotADomain("Give the website's address, like acme.com.")
    if len(text) > ADDRESS_MOST:
        raise NotADomain("That address is too long to be a website's.")
    if not SCHEME.match(text):
        text = "https://" + text.lstrip("/")
    try:
        parts = urlsplit(text)
    except ValueError:
        raise NotADomain("That is not a website's address.") from None
    if parts.scheme.lower() not in ("http", "https"):
        raise NotADomain("Give a website's address (http or https), like acme.com.")
    if "@" in parts.netloc:
        raise NotADomain("That address carries a user name or password; give the site's address alone, like acme.com.")
    host = (parts.hostname or "").rstrip(".")
    if not host:
        raise NotADomain("That address names no website.")
    try:
        ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        pass
    else:
        raise NotADomain("That is a network address, not a website's name. Give its name, like acme.com.")
    try:
        host = unicodedata.normalize("NFC", host).encode("idna").decode("ascii").lower()
    except UnicodeError:
        raise NotADomain("That website's name is not one the web can reach.") from None
    if len(host) > NAME_MOST:
        raise NotADomain(f"A website's name is at most {NAME_MOST} characters.")
    labels = host.split(".")
    if labels[0] == "www" and len(labels) > 2:
        labels = labels[1:]
    if not all(LABEL.fullmatch(label) for label in labels):
        raise NotADomain("That is not a website's name.")
    if len(labels) < 2:
        raise NotADomain("That name is not a public website's; give the whole name, like acme.com.")
    domain = ".".join(labels)
    if labels[-1].isdigit() or any(domain == suffix or domain.endswith("." + suffix) for suffix in PRIVATE_SUFFIXES):
        raise NotADomain("That name is not a public website's.")
    return domain


def plain(value: Any, most: int) -> str:
    """A string of an answer as the kit keeps it: one line, no control characters, at most `most` characters."""
    if not isinstance(value, str):
        return ""
    text = " ".join("".join(character for character in value if unicodedata.category(character)[0] != "C").split())
    return text[:most]


def hex_of(value: Any) -> str | None:
    """A color as `#rrggbb` (or `#rrggbbaa`), lowercase, or `None` for anything that is not a hex color."""
    found = HEX.fullmatch(value.strip()) if isinstance(value, str) else None
    if found is None:
        return None
    digits = found.group(1).lower()
    return "#" + ("".join(digit * 2 for digit in digits) if len(digits) == 3 else digits)


def size_of(item: dict[str, Any]) -> tuple[int | None, int | None]:
    """A file's width and height as the answer gives them, each a positive whole number or `None`."""
    resolution = item.get("resolution") if isinstance(item.get("resolution"), dict) else {}

    def whole(value: Any) -> int | None:
        return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value < 100_000 else None

    return whole(resolution.get("width")), whole(resolution.get("height"))


def font_of(group: Any) -> dict[str, Any] | None:
    """A style guide's font group as `{family, weight?}`, from its own keys or the first of its parts that has a family."""
    if not isinstance(group, dict):
        return None
    family = plain(group.get("fontFamily") or group.get("font_family") or group.get("family"), NAME_MOST_CHARACTERS)
    if not family:
        nested = [font_of(value) for value in group.values() if isinstance(value, dict)]
        return next((one for one in nested if one), None)
    weight = group.get("fontWeight", group.get("font_weight", group.get("weight")))
    font: dict[str, Any] = {"family": family.split(",")[0].strip().strip("'\"") or family}
    if isinstance(weight, (int, str)) and not isinstance(weight, bool) and str(weight).strip().isdigit():
        font["weight"] = int(str(weight).strip())
    return font


def styleguide_of(answer: Any) -> tuple[dict[str, str], dict[str, Any], str]:
    """A style guide's answer as the kit reads it: each role's hex color, the fonts by group, and the mode ('' unknown)."""
    guide = answer.get("styleguide") if isinstance(answer, dict) else None
    if not isinstance(guide, dict):
        return {}, {}, ""
    colors = guide.get("colors") if isinstance(guide.get("colors"), dict) else {}
    roles = {role: found for role in ROLES if (found := hex_of(colors.get(role)))}
    typography = guide.get("typography") if isinstance(guide.get("typography"), dict) else {}
    fonts: dict[str, Any] = {}
    for key, group in FONT_GROUPS.items():
        font = font_of(typography.get(key))
        if font and group not in fonts:
            fonts[group] = font
    mode = guide.get("mode") if guide.get("mode") in ("light", "dark") else ""
    return roles, fonts, mode


def brand_of(answer: Any) -> dict[str, Any] | None:
    """The `brand` of a simplified answer that says `ok`, or `None` for one that names no brand."""
    if not isinstance(answer, dict) or answer.get("status") not in (None, "ok") or not isinstance(answer.get("brand"), dict):
        return None
    return answer["brand"]


def kit_from(domain: str, brand: dict[str, Any], guide: Any) -> dict[str, Any]:
    """The kit as the project keeps it, before its files: the brand's name, palette, fonts, and mode.

    The palette is the brand's colors in its order, each with its name and
    where it was seen (`logo` or `site`), and the role the style guide gives
    a color of the same hex; a role's color the palette lacks is added after
    it. Files are added by the caller as they are kept.
    """
    roles, fonts, mode = styleguide_of(guide)
    colors: list[dict[str, Any]] = []
    for item in brand.get("colors") or []:
        found = hex_of(item.get("hex")) if isinstance(item, dict) else None
        if found is None or any(color["hex"] == found for color in colors):
            continue
        color: dict[str, Any] = {"hex": found, "name": plain(item.get("name"), NAME_MOST_CHARACTERS)}
        if item.get("source") in ("logo", "site"):
            color["source"] = item["source"]
        colors.append(color)
    for role, found in roles.items():
        same = next((color for color in colors if color["hex"] == found and "role" not in color), None)
        if same is None:
            same = {"hex": found, "name": role, "source": "site"}
            colors.append(same)
        same["role"] = role
    kit: dict[str, Any] = {
        "domain": domain,
        "title": plain(brand.get("title"), TITLE_MOST) or domain,
        "colors": colors[:COLORS_MOST],
        "fonts": fonts,
        "mode": mode,
    }
    return kit


def files_of(brand: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    """The logos and backdrops to fetch, each `{url, kind, mode, width, height}`, and the addresses skipped unfetched.

    Only an HTTPS address on `MEDIA_HOSTS` is fetched; the first
    `LOGOS_MOST` logos and icons and `BACKDROPS_MOST` backdrops of those are.
    """
    skipped: list[str] = []

    def fetchable(item: Any) -> bool:
        url = item.get("url") if isinstance(item, dict) else None
        if not isinstance(url, str):
            return False
        try:
            parts = urlsplit(url)
            host = (parts.hostname or "").lower()
            allowed = parts.scheme == "https" and host in MEDIA_HOSTS and not (parts.username or parts.password)
        except ValueError:
            host, allowed = "", False
        if not allowed:
            skipped.append(plain(host, NAME_MOST) or "an address")
        return allowed

    logos = []
    for item in [one for one in brand.get("logos") or [] if fetchable(one)][:LOGOS_MOST]:
        width, height = size_of(item)
        kind = "icon" if item.get("type") == "icon" else "logo"
        mode = item.get("mode") if item.get("mode") in ("light", "dark") else ""
        logos.append({"url": item["url"], "kind": kind, "mode": mode, "width": width, "height": height})
    backdrops = []
    for item in [one for one in brand.get("backdrops") or [] if fetchable(one)][:BACKDROPS_MOST]:
        width, height = size_of(item)
        backdrops.append({"url": item["url"], "kind": "backdrop", "mode": "", "width": width, "height": height})
    return logos, backdrops, skipped


def label_of(item: dict[str, Any]) -> str:
    """How a kit's file is labeled: `logo light`, `icon dark`, `backdrop`."""
    return " ".join(part for part in (item["kind"], item["mode"]) if part)


def svg_is_inert(data: bytes) -> bool:
    """Whether an SVG holds nothing that runs, loads, or links, as the module docblock lists; `False` for one that does not parse."""
    lowered = data.lower()
    if any(word in lowered for word in SVG_WORDS):
        return False
    try:
        root = ElementTree.fromstring(data)
    except (ElementTree.ParseError, ValueError):
        return False
    if root.tag.rsplit("}", 1)[-1].lower() != "svg":
        return False
    for element in root.iter():
        if not isinstance(element.tag, str) or element.tag.rsplit("}", 1)[-1].lower() in SVG_ACTIVE:
            return False
        for name, value in element.attrib.items():
            local = name.rsplit("}", 1)[-1].lower()
            if local.startswith("on"):
                return False
            if local in ("href", "src") and not value.strip().lower().startswith(SVG_REFERENCES):
                return False
            if "url(" in value.lower() and not re.fullmatch(r"\s*url\(\s*['\"]?#[^)]*\)\s*", value, re.IGNORECASE):
                return False
    return True


def image_type(data: bytes) -> str | None:
    """The media type a kit's file is kept as, by its own bytes, or `None` for one that is no picture the kit keeps."""
    for signature, media_type in SIGNATURES.items():
        if data.startswith(signature):
            return media_type
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[4:8] == b"ftyp" and data[8:12] in (b"avif", b"avis"):
        return "image/avif"
    head = data.lstrip(b"\xef\xbb\xbf \t\r\n")[:5].lower()
    if head.startswith((b"<svg", b"<?xml")) and svg_is_inert(data):
        return "image/svg+xml"
    return None


ENDINGS = {"image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp", "image/avif": ".avif", "image/svg+xml": ".svg"}
