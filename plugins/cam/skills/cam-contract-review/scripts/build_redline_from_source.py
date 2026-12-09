#!/usr/bin/env python3
"""
build_redline_from_source.py - F2: a Word-style, formatting-PRESERVING, minimal tracked-changes redline.

What lawyers expect (and re-run in Word themselves if they don't get it): a redline that marks ONLY the words
that actually changed, in place, with everything else keeping its exact original formatting, so a small change
looks small and no line reads as "changed" just because a font or spacing differs. This builder delivers that.

How: it ingests the ORIGINAL counterparty .docx and, for each changed paragraph, computes a WORD-LEVEL diff
(difflib) between the original paragraph text and the new text, then rewrites only that paragraph's run content
as minimal tracked deletions/insertions, carrying each original run's formatting (w:rPr) AND its run attributes
onto the unchanged and deleted text. Every other part of the file (numbering.xml, styles.xml, settings.xml,
headers/footers, cross-reference fields) is copied BYTE-FOR-BYTE, so automatic clause numbering keeps
auto-updating and "as defined in Section 4.2" cross-reference fields stay live. Standard library only.

RUN ATTRIBUTES (the 2026-09-28 fix). Word stamps almost every run it saves with revision-save identifiers:
<w:r w:rsidR="00A12B4C" w:rsidRPr="00FF0102">. Until this version the run pattern required a BARE <w:r>, so a
document Word had actually saved matched nothing and every change came back UNMATCHED: a real draft carried 227
attributed runs and zero bare ones, and all 14 changes were reported as unmatchable "multi-run/field"
paragraphs. Attributes are now accepted and carried through verbatim on unchanged and deleted text. An
insertion is new content, so it is emitted without them and Word stamps its own.

Paragraphs that contain a field (cross-reference, TOC, hyperlink), that hold no plain text runs, or whose runs
are separated by something this builder will not silently drop, are left UNTOUCHED and REPORTED with the
SPECIFIC reason rather than a generic one; reword such a clause by hand.

INPUT (JSON, argv[1] path or stdin):
{
  "source": "original.docx",                 # or argv[2]; the counterparty's own Word file
  "author": "CAM - per FFR guardrails",      # tracked-change + comment author
  "changes": [                               # PREFERRED: give the whole new paragraph text; the diff is minimal
    { "para": "<a distinctive substring of the ORIGINAL paragraph, to locate it>",
      "new":  "<the full replacement text for that paragraph>",
      "comment": { "text": "why", "author": "..." } },       # optional

    { "insert_after": "<a distinctive substring of the paragraph this follows>",
      "new":  "<the whole text of the NEW paragraph>",        # a whole new clause, as its own paragraph
      "comment": { "text": "why" } }                          # numbering + style are copied from the paragraph
  ],                                                          # above, and the paragraph mark is marked inserted
  "edits": [                                 # convenience: single find/replace inside its paragraph
    { "find": "five (5)", "to": "seven (7)", "comment": {...} }
  ],
  "smart_quotes": "auto"                     # auto (default) | true | false, see TYPOGRAPHY below
}

OUTPUT: a .docx at argv[3] (default redline.docx) + a matching HTML preview (argv[4]) that renders the same
word-level redline. Prints applied/unmatched; unmatched are LOUD, and each names WHY (a partial redline
reported as complete is the costliest error).

USAGE:  python3 build_redline_from_source.py changes.json original.docx redline.docx redline.html
        Optional --version-label "CAM's 2026-09-23 redline vs. original 2026-09-21" adds a comment bubble
        anchored at the very start of the document body naming the version pair. Absent the flag, no bubble.

TYPOGRAPHY. Comparison is typography-insensitive: curly quotes/apostrophes and non-breaking or other unicode
spaces are folded to straight quotes / regular spaces for the diff ONLY, so a cosmetic-only difference produces
no mark; unchanged text is always emitted as the original bytes. Separately, replacement text is SMARTENED to
match the document it is going into: if the original uses curly quotes, straight quotes and apostrophes typed
in "new" are converted before they are inserted, so an inserted clause does not read in a different typeface
from the clause around it. Set "smart_quotes": false to switch that off. Within a genuinely changed region a
character-level pass keeps the shared leading/trailing text unmarked and marks only the characters that changed.
"""
import sys, json, re, html, difflib, datetime, zipfile

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

def esc(s): return html.escape(str(s if s is not None else ""), quote=True)
def now_iso(): return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
def initials(name):
    parts = [p for p in str(name or "").replace("-", " ").split() if p]
    return "".join(p[0] for p in parts[:3]).upper() or "CAM"

PARA_RE = re.compile(r"<w:p\b.*?</w:p>", re.S)

# A "simple" run: one that holds nothing but literal text. Group 1 is the run's own attributes (Word's rsid
# stamps, usually), group 2 its formatting, group 3 the text. Accepting group 1 is the whole 2026-09-28 fix;
# requiring a bare <w:r> made this builder useless against any document Word itself had saved.
# Group 1 is the run's own attributes, group 2 its formatting, group 3 its BODY.
#
# TWO FIXES HERE, both from the Irvine Company consent form on 2026-10-03.
#
# (a) The rPr group was `.*?` under re.S, which is lazy but still BACKTRACKS PAST the first
#     </w:rPr> to reach a <w:t>. Against a label run, a tab-only run and a text run, the "rPr" it
#     captured for the third run was `<w:rPr>X</w:rPr><w:tab/></w:r><w:r><w:rPr>Y</w:rPr>`: a tab
#     and a run boundary swallowed into what the builder believed was one run's formatting. Every
#     piece that run was later split into repeated the tab. `_why_unusable` could not see it,
#     because the tab run was no longer BETWEEN two matches, it was INSIDE one. The group now
#     cannot cross a </w:rPr>.
#
# (b) The body had to be a single <w:t> directly after the rPr, so a run holding `<w:tab/><w:t>`
#     or `<w:lastRenderedPageBreak/><w:t>` matched nothing at all. Of the 73 paragraphs with text
#     in that form, 20 had builder-visible text that differed from their actual text, which is how
#     a clause label came to be marked as deleted. The body is now any run of tabs, page-break
#     markers and text pieces; read it with _run_text.
#
# (c) An EMPTY run property is written `<w:rPr/>`, self-closing, not `<w:rPr></w:rPr>`. A pattern
#     that accepts only the paired form silently matches nothing on those runs, which looks
#     exactly like the text not being there.
SIMPLE_RUN_RE = re.compile(
    r'<w:r(\s[^>]*?)?>(<w:rPr\s*/>|<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>)?'
    r'((?:<w:tab/>|<w:br/>|<w:lastRenderedPageBreak/>|<w:t[^>]*>[^<]*</w:t>)+)</w:r>', re.S)

TAB = "\t"
# A SOFT LINE BREAK (Shift+Enter) as a single character in the text stream, so a paragraph carrying one
# can be diffed and rebuilt like any other. Only the bare <w:br/> qualifies: <w:br w:type="page"/> and
# column breaks are layout, not text, and must stay a boundary this builder will not rebuild across.
# Added 2026-11-08 after NLP Logix's four state handbooks, which are converted documents and full of them.
BRK = "\u2028"

def _run_text(m):
    """A run's text as the document reads it. A tab IS text: it is what separates a manual clause
    label from its clause, and dropping it silently reflows the paragraph. A soft line break is text
    for the same reason. A lastRenderedPageBreak is a layout cache Word regenerates, so it
    contributes nothing and is not carried through."""
    out = []
    for piece in re.finditer(r'<w:tab/>|<w:br/>|<w:lastRenderedPageBreak/>|<w:t[^>]*>([^<]*)</w:t>',
                             m.group(3)):
        if piece.group(0) == "<w:tab/>":
            out.append(TAB)
        elif piece.group(0) == "<w:br/>":
            out.append(BRK)
        elif piece.group(0).startswith("<w:t"):
            out.append(html.unescape(piece.group(1)))
    return "".join(out)

def _text_pieces(text):
    """Split a text run into <w:t> and <w:tab/> parts, so a tab is emitted as a tab and never as a
    literal tab character inside <w:t>, which Word renders as a space."""
    return "".join(_pieces(text, "w:t")) or '<w:t xml:space="preserve"></w:t>'

# The sentinel characters that stand for an element rather than for text, and the element each emits.
_SENTINELS = {TAB: "<w:tab/>", BRK: "<w:br/>"}
_SENT_RE = re.compile("([%s%s])" % (re.escape(TAB), re.escape(BRK)))

def _pieces(text, text_tag):
    """Split a text string into <w:t>/<w:delText> parts and the standalone elements a sentinel stands
    for, so a tab is emitted as a tab and a line break as a break, never as a literal character inside
    <w:t> (which Word renders as a space, silently reflowing the paragraph)."""
    out = []
    for chunk in _SENT_RE.split(text):
        if not chunk:
            continue
        if chunk in _SENTINELS:
            out.append(_SENTINELS[chunk])
        else:
            out.append('<%s xml:space="preserve">%s</%s>' % (text_tag, esc(chunk), text_tag))
    return out

FIELD_MARKERS = ("w:fldChar", "w:instrText", "w:fldSimple", "w:hyperlink")

# Elements that may sit between runs and that this builder will silently drop when it rebuilds a paragraph.
# w:proofErr is spell/grammar-check state that Word regenerates on its own, so dropping it changes nothing a
# reader or a lawyer can see. NOTHING ELSE belongs on this list: a bookmark, for instance, is what a
# cross-reference points at, so a paragraph with one interleaved is reported rather than rebuilt without it.
# w:lastRenderedPageBreak joins it for the same reason: Word writes it as a layout cache and
# recomputes it on the next save, so a paragraph is not "unusable" merely for carrying one.
INERT_RE = re.compile(r"<w:proofErr\b[^>]*/>|<w:lastRenderedPageBreak\s*/>")

def _plain_run(attrs, rpr, text):
    return '<w:r%s>%s%s</w:r>' % (attrs, rpr, _text_pieces(text))
def _del_run(attrs, rpr, text, cid, author, date):
    body = "".join(_pieces(text, "w:delText"))
    return '<w:del w:id="%d" w:author="%s" w:date="%s"><w:r%s>%s%s</w:r></w:del>' % (cid, esc(author), date, attrs, rpr, body)
def _ins_run(rpr, text, cid, author, date):
    # An insertion is new content. It carries the formatting of the text it sits among, but never the original
    # run's rsid attributes: those identify a save of the counterparty's, and this text was not in it.
    return '<w:ins w:id="%d" w:author="%s" w:date="%s"><w:r>%s%s</w:r></w:ins>' % (cid, esc(author), date, rpr, _text_pieces(text))

def _tokens(s):
    # word-level tokens (Word compares by word): non-space chunks and whitespace chunks, order-preserving.
    return re.findall(r"\S+|\s+", s)

# Typographic normalization for COMPARISON ONLY. Every entry is a 1-char -> 1-char map, so string length is
# preserved and the per-char format map stays aligned. Curly quotes/apostrophes fold to straight, and
# non-breaking and other unicode spaces fold to a regular space. This never touches the emitted bytes:
# unchanged spans are always emitted from the ORIGINAL text, so a cosmetic-only difference produces no mark.
_TYPO_MAP = {
    "‘": "'", "’": "'", "‚": "'", "‛": "'", "′": "'",
    "“": '"', "”": '"', "„": '"', "‟": '"', "″": '"',
    " ": " ", " ": " ", " ": " ", " ": " ", " ": " ",
    " ": " ", " ": " ", " ": " ", " ": " ", " ": " ",
    " ": " ", " ": " ", " ": " ", " ": " ", "　": " ",
    # A soft line break folds to a space FOR COMPARISON ONLY. An author writing the replacement text
    # reads the paragraph as one sentence and types a space where the document holds a Shift+Enter;
    # folding here means that difference produces no mark and the ORIGINAL break is emitted untouched,
    # exactly as the curly-quote fold above works. The one thing it costs: a break cannot be removed
    # by replacement text, which stays a hand edit in Word.
    BRK: " ",
}
def _norm(s):
    """Normalize a string for comparison keys only (curly -> straight quotes, unicode -> regular space).
    Length preserving; never used for emitted output."""
    return "".join(_TYPO_MAP.get(c, c) for c in s)

# ---- typography of REPLACEMENT text -----------------------------------------------------------------------
# The comparison fold above stops a cosmetic difference producing a mark. It does not stop a straight
# apostrophe typed in "new" being INSERTED into a document that uses curly ones, which is a visible mismatch in
# the delivered redline and had to be corrected by hand on 2026-09-28. So replacement text is smartened to the
# convention the source document actually uses, before it is diffed or emitted.
_CURLY = "‘’“”"

_WT_RE = re.compile(r"<w:t[^>]*>([^<]*)</w:t>", re.S)

def _doc_prefers_curly(document_xml):
    """Does this document write curly quotes? Counted over the document's TEXT ONLY.

    Counting the raw XML instead gets this wrong every time and silently: every attribute in the file is
    wrapped in straight double quotes, so xml:space="preserve" alone swamps the real punctuation and a
    thoroughly curly document reads as a straight one."""
    text = "".join(html.unescape(t) for t in _WT_RE.findall(document_xml))
    curly = sum(text.count(c) for c in _CURLY)
    straight = text.count("'") + text.count('"')
    return curly > 0 and curly >= straight

def _smarten(s):
    """Straight quotes and apostrophes -> curly, by position: opening after nothing, whitespace or an opening
    bracket; closing otherwise. Length preserving."""
    out = []
    for i, c in enumerate(s):
        prev = s[i - 1] if i else ""
        opening = (prev == "" or prev.isspace() or prev in "([{“‘" + "\u2014" + "-/")
        if c == "'":
            out.append("‘" if opening else "’")
        elif c == '"':
            out.append("“" if opening else "”")
        else:
            out.append(c)
    return "".join(out)

def _affix_lengths(a, b):
    """Common leading (prefix) and trailing (suffix) length shared by normalized strings a and b, without the two
    regions overlapping. Used to keep the shared start/end of a changed region unmarked."""
    m = min(len(a), len(b))
    p = 0
    while p < m and a[p] == b[p]:
        p += 1
    s = 0
    while s < (m - p) and a[len(a) - 1 - s] == b[len(b) - 1 - s]:
        s += 1
    return p, s

def _emit_by_fmt(text, char_fmt, start, kind, ids, author, date):
    """Emit text as runs grouped by consecutive identical (attributes, rPr), so unchanged and deleted text keeps
    its exact original formatting AND its original run attributes. kind = 'plain' | 'del'. char_fmt maps
    absolute char index -> (attrs, rPr). Consumes len(text) chars starting at `start`."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        fmt = char_fmt[start + i] if (start + i) < len(char_fmt) else (char_fmt[-1] if char_fmt else ("", ""))
        j = i + 1
        while j < n and ((start + j) < len(char_fmt)) and char_fmt[start + j] == fmt:
            j += 1
        chunk = text[i:j]
        attrs, rpr = fmt
        if kind == "plain":
            out.append(_plain_run(attrs, rpr, chunk))
        else:
            out.append(_del_run(attrs, rpr, chunk, ids(), author, date))
        i = j
    return "".join(out)

def _rebuild_paragraph_runs(old_text, new_text, char_fmt, comment, author, date, ids, com):
    """Word-level diff old->new; return the run XML for the paragraph body (minimal tracked changes).
    Comparison uses normalized token keys (so cosmetic-only typography never surfaces), but emitted unchanged
    text is always the ORIGINAL bytes. Within a genuinely changed (replace) region, a character-level pass
    keeps the shared leading/trailing substrings unmarked and marks only the truly changed characters."""
    ot = _tokens(old_text)
    nt = _tokens(new_text)
    sm = difflib.SequenceMatcher(None, [_norm(t) for t in ot], [_norm(t) for t in nt], autojunk=False)
    pos = 0  # char index into old_text
    pieces = []
    cmt_id = None
    if comment and str(comment.get("text", "")).strip():
        cmt_id = com(comment.get("author") or author, comment.get("text"))
        pieces.append('<w:commentRangeStart w:id="%d"/>' % cmt_id)
    ins_rpr = char_fmt[0][1] if char_fmt else ""
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        old_seg = "".join(ot[i1:i2])
        new_seg = "".join(nt[j1:j2])
        if tag == "equal":
            pieces.append(_emit_by_fmt(old_seg, char_fmt, pos, "plain", ids, author, date))
            if old_seg and (pos + len(old_seg) - 1) < len(char_fmt):
                ins_rpr = char_fmt[pos + len(old_seg) - 1][1]
            pos += len(old_seg)
        elif tag == "delete":
            pieces.append(_emit_by_fmt(old_seg, char_fmt, pos, "del", ids, author, date))
            pos += len(old_seg)
        elif tag == "insert":
            rpr = char_fmt[pos][1] if pos < len(char_fmt) else ins_rpr
            pieces.append(_ins_run(rpr, new_seg, ids(), author, date))
        elif tag == "replace":
            # character-level refinement: keep the shared leading/trailing substrings unmarked, mark only the
            # characters that truly changed. Prefix/suffix are compared on normalized keys but emitted as the
            # ORIGINAL old bytes.
            on, nn = _norm(old_seg), _norm(new_seg)
            p, s = _affix_lengths(on, nn)
            if p:
                pieces.append(_emit_by_fmt(old_seg[:p], char_fmt, pos, "plain", ids, author, date))
            mid_old = old_seg[p:len(old_seg) - s]
            mid_new = new_seg[p:len(new_seg) - s]
            if mid_old:
                pieces.append(_emit_by_fmt(mid_old, char_fmt, pos + p, "del", ids, author, date))
            if mid_new:
                rpr = char_fmt[pos + p][1] if (pos + p) < len(char_fmt) else ins_rpr
                pieces.append(_ins_run(rpr, mid_new, ids(), author, date))
            if s:
                tail_start = len(old_seg) - s
                pieces.append(_emit_by_fmt(old_seg[tail_start:], char_fmt, pos + tail_start, "plain", ids, author, date))
            pos += len(old_seg)
    if cmt_id is not None:
        pieces.append('<w:commentRangeEnd w:id="%d"/><w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr><w:commentReference w:id="%d"/></w:r>' % (cmt_id, cmt_id))
    return "".join(pieces)

# ---- locating a paragraph, and saying precisely why one could not be used ----------------------------------

def _runs_of(para):
    return list(SIMPLE_RUN_RE.finditer(para))

def _text_of(runs):
    return "".join(_run_text(r) for r in runs)

def _contains(haystack, needle):
    """Substring test that ignores curly-vs-straight quotes and unicode spaces, so a locate string typed with
    straight quotes still finds a paragraph Word stored with curly ones. _norm is length preserving, so this is
    a true substring test, not an approximation."""
    return _norm(needle) in _norm(haystack)

WRAPPER_RE = re.compile(r"<(w:hyperlink|w:fldSimple)\b[^>]*>.*?</\1>", re.S)

def _segments_of(para):
    """The paragraph's text runs grouped into STRETCHES OF ADJACENT runs.

    A paragraph is not always one rebuildable block. A hyperlink, a cross-reference field or an image run
    sits between runs, cannot be rebuilt, and must survive byte-for-byte; so it ends one stretch and begins
    the next. Working a stretch at a time is what lets a sentence beside a live link be edited while the
    link is left exactly as the counterparty wrote it, instead of refusing the whole paragraph."""
    segs, cur = [], []
    for r in SIMPLE_RUN_RE.finditer(para):
        if cur and INERT_RE.sub("", para[cur[-1].end():r.start()]).strip():
            segs.append(cur); cur = []
        cur.append(r)
    if cur:
        segs.append(cur)
    return segs

def _enclosing_wrapper(para, seg):
    """The hyperlink or field element this stretch sits INSIDE, if any. Its runs are the thing's display
    text, so rebuilding them is rebuilding the field."""
    for m in WRAPPER_RE.finditer(para):
        if m.start() <= seg[0].start() and seg[-1].end() <= m.end():
            return m.group(1)
    return None

def _splitter_name(para, seg):
    """What divides this paragraph's text, named as specifically as the XML allows."""
    lo, hi = (seg[0].start(), seg[-1].end()) if seg else (len(para), len(para))
    for m in WRAPPER_RE.finditer(para):
        if m.end() <= lo or m.start() >= hi:
            return m.group(1)
    for mk in FIELD_MARKERS:
        if mk in para:
            return mk
    rest = INERT_RE.sub("", SIMPLE_RUN_RE.sub("", para))
    tags = [t for t in sorted(set(re.findall(r"<(w:[A-Za-z]+)", rest)))
            if t not in ("w:p", "w:pPr", "w:rPr", "w:numPr", "w:ilvl", "w:numId", "w:pStyle")]
    return tags[0] if tags else "something this builder cannot rebuild"

def _unreached_text(para, seg):
    """Visible text in this paragraph that the chosen stretch does NOT cover.

    This is the guard for the 2026-10-28 silent miss. A run holding a line break was not a 'simple' run, so
    the text after the break was absent from the string the builder diffed against; a replacement written
    from what a reader sees was therefore diffed against HALF the paragraph, the other half came back as an
    insertion beside the original it duplicated, and the run reported the change applied. Text this builder
    cannot see must make it refuse and say so, never quietly shorten the paragraph it is comparing."""
    if not seg:
        return ""
    lo, hi = seg[0].start(), seg[-1].end()
    out = []
    for m in re.finditer(r"<w:t[^>]*>([^<]*)</w:t>", para):
        if m.start() < lo or m.end() > hi:
            t = html.unescape(m.group(1))
            if t.strip():
                out.append(t)
    return "".join(out)

def _why_unusable(para, seg):
    """None if this stretch of runs can be rebuilt; otherwise the SPECIFIC reason it cannot.

    A generic reason is worse than none: on 2026-09-28 every failure printed 'multi-run/field paragraph' when
    the actual cause was run attributes, and that sent the reader looking in the wrong place for an hour."""
    if not seg:
        if re.search(r"<w:r[\s>]", para):
            return ("RUN TYPE NOT HANDLED: this paragraph's runs hold something other than plain text "
                    "(an image, a page or column break, a footnote reference, a symbol). Reword it by hand.")
        return "NO TEXT RUNS: this paragraph holds no text to change."
    wrap = _enclosing_wrapper(para, seg)
    if wrap:
        return ("FIELD PRESENT (%s): the text you located IS the display text of a %s, so rebuilding it "
                "would rebuild the field. The paragraph is left untouched; reword it by hand in Word."
                % (wrap, wrap))
    span = para[seg[0].start():seg[-1].end()]
    present = [mk for mk in FIELD_MARKERS if mk in span]
    if present:
        return ("FIELD PRESENT (%s): rebuilding would risk the field, so the paragraph is left untouched. "
                "Reword this clause by hand." % ", ".join(present))
    return None

def _locate(document_xml, locate):
    """Return (match, para, seg, reason). seg is the stretch of adjacent runs holding the located text;
    reason is None when that stretch can be rebuilt."""
    for m in PARA_RE.finditer(document_xml):
        para = m.group(0)
        segs = _segments_of(para)
        for seg in segs:
            if _contains(_text_of(seg), locate):
                return m, para, seg, _why_unusable(para, seg)
        # a paragraph whose text matches but whose runs this builder cannot read still has to be reported as a
        # match, or the reason comes back as "text not found" and points at the wrong thing entirely.
        raw = html.unescape(re.sub(r"<[^>]+>", "", para))
        if raw.strip() and _contains(raw, locate):
            if not segs:
                return m, para, [], _why_unusable(para, [])
            # the paragraph's visible text holds the locate string but no single stretch does: it runs
            # across something that cannot be rebuilt. Say THAT, rather than "not found".
            return m, para, [], (
                "LOCATE SPANS %s: this paragraph contains your text, but it is divided by %s and no single "
                "stretch of runs holds all of it. Locate a substring on one side of it instead."
                % (_splitter_name(para, segs[0]), _splitter_name(para, segs[0])))
    return None, None, None, ("TEXT NOT FOUND: no paragraph contains that substring. Check for a line break "
                              "inside it, a different dash or space character, or text that Word split across "
                              "a field.")

# ---- paragraph insertion ----------------------------------------------------------------------------------

def _ppr_of(para):
    """The paragraph's own <w:pPr>, which carries its numbering (w:numPr) and style. Anchored to the opening
    tag so a w:pPr nested inside a revision record cannot be picked up by mistake."""
    m = re.match(r"<w:p\b[^>]*>\s*(<w:pPr>.*?</w:pPr>)", para, re.S)
    return m.group(1) if m else ""

def _ppr_marked_inserted(ppr, cid, author, date):
    """Mark the PARAGRAPH MARK itself as inserted. Without this Word shows the new text as an insertion but
    treats the paragraph break as original, which is what makes an accepted redline come out one paragraph
    short. w:rPr is the last child of w:pPr, and w:ins is the first child of that w:rPr."""
    ins = '<w:ins w:id="%d" w:author="%s" w:date="%s"/>' % (cid, esc(author), date)
    if not ppr:
        return '<w:pPr><w:rPr>%s</w:rPr></w:pPr>' % ins
    if "<w:rPr/>" in ppr:
        return ppr.replace("<w:rPr/>", "<w:rPr>%s</w:rPr>" % ins, 1)
    if "<w:rPr>" in ppr:
        return ppr.replace("<w:rPr>", "<w:rPr>" + ins, 1)
    return ppr.replace("</w:pPr>", "<w:rPr>%s</w:rPr></w:pPr>" % ins)

def _new_paragraph(after_para, after_runs, text, comment, author, date, ids, com):
    """A whole new paragraph, inserted after `after_para` and copying its numbering and style so a new clause
    takes its own number in the list rather than being tacked onto the end of the clause above it."""
    ppr = _ppr_marked_inserted(_ppr_of(after_para), ids(), author, date)
    rpr = (after_runs[0].group(2) or "") if after_runs else ""
    pieces = []
    cmt_id = None
    if comment and str(comment.get("text", "")).strip():
        cmt_id = com(comment.get("author") or author, comment.get("text"))
        pieces.append('<w:commentRangeStart w:id="%d"/>' % cmt_id)
    pieces.append(_ins_run(rpr, text, ids(), author, date))
    if cmt_id is not None:
        pieces.append('<w:commentRangeEnd w:id="%d"/><w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr><w:commentReference w:id="%d"/></w:r>' % (cmt_id, cmt_id))
    return "<w:p>" + ppr + "".join(pieces) + "</w:p>"

# ---- applying the changes ---------------------------------------------------------------------------------

def _new_text_for(ch, old_text, smarten):
    if "new" in ch:
        t = ch.get("new", "")
    else:
        find, to = ch.get("find"), (ch.get("to", "") or "")
        if find in old_text:
            t = old_text.replace(find, to, 1)
        else:
            # locate the find string on normalized keys (length preserving), so a curly apostrophe in the
            # document does not defeat a straight one in the spec.
            i = _norm(old_text).find(_norm(find))
            t = old_text if i < 0 else old_text[:i] + to + old_text[i + len(find):]
    return _smarten(t) if smarten else t

# A manually typed clause label: "1.", "A.", "IV.", "2.1", followed by the tab that separates it
# from the clause. Most landlord and law-firm forms number this way rather than with Word's
# automatic numbering, so the label is ordinary text in the same paragraph as the clause.
MANUAL_LABEL_RE = re.compile(r"^\s*((?:\d+(?:\.\d+)*|[A-Za-z]{1,4})[.)])\t")

def _label_would_be_lost(old_text, new_text):
    """The replacement text for a manually numbered clause almost always gets written as the clause
    alone, because that is what a reader sees as the clause. The label and its tab live in the same
    paragraph, so replacing the paragraph with the clause alone DELETES THE NUMBERING, and a
    tracked-change deleting "A." is both wrong and easy to accept without noticing.

    On the Irvine Company consent form this is what put struck-through clause labels into a redline
    that reported 16 of 16 applied. Returning a reason here turns that into a refusal naming the
    label, which the author fixes by writing "A.\tFor valuable consideration..." instead."""
    m = MANUAL_LABEL_RE.match(old_text)
    if not m:
        return None
    label = m.group(1)
    if MANUAL_LABEL_RE.match(new_text or ""):
        return None
    return ('CLAUSE LABEL WOULD BE DELETED: this paragraph begins with the manual label "%s" '
            'followed by a tab, and your replacement does not. Applying it would mark the label as '
            'deleted and renumber nothing. Start the replacement with "%s\\t" to keep it.' % (label, label))

def apply_changes(document_xml, changes, author, date, smarten=False):
    id_ctr = [1]; com_ctr = [1]; comments = []
    applied, unmatched = [], []
    def ids(): v = id_ctr[0]; id_ctr[0] += 1; return v
    def com(a, t): cid = com_ctr[0]; com_ctr[0] += 1; comments.append((cid, a, date, t)); return cid

    for ch in changes:
        insert_mode = bool(ch.get("insert_after"))
        locate = ch.get("insert_after") or ch.get("para") or ch.get("find")
        if not locate:
            continue
        m, para, runs, reason = _locate(document_xml, locate)
        if m is None or (reason and not insert_mode):
            unmatched.append((locate, reason))
            continue
        if insert_mode:
            if not runs:
                unmatched.append((locate, reason or "NO TEXT RUNS: cannot copy this paragraph's formatting."))
                continue
            text = _smarten(ch.get("new", "")) if smarten else ch.get("new", "")
            block = _new_paragraph(para, runs, text, ch.get("comment"),
                                   ch.get("author") or author, date, ids, com)
            document_xml = document_xml[:m.end()] + block + document_xml[m.end():]
            applied.append(locate)
            continue

        old_text = _text_of(runs)
        # A whole-paragraph replacement addresses the paragraph as a READER sees it. If part of that
        # paragraph sits outside the stretch of runs we can rebuild, the replacement can only ever be
        # applied to a fraction of what the author meant, and the remainder stays put beside it. Refuse,
        # and name what divides it. A targeted find/to edit is still allowed, because it addresses a
        # substring rather than the whole, and the author can aim it at one side.
        if "new" in ch:
            unreached = _unreached_text(para, runs)
            if unreached.strip():
                unmatched.append((locate, (
                    "SPLIT PARAGRAPH, FIELD PRESENT (%s): this paragraph's text is divided by %s, so a "
                    "whole-paragraph replacement could only be applied to one side of it. Nothing was "
                    "changed. Use a targeted find/to edit on one side, or reword it by hand. The text this "
                    "replacement could not reach: \"%s\"."
                    % (_splitter_name(para, runs), _splitter_name(para, runs), unreached.strip()[:120]))))
                continue
        why = _label_would_be_lost(old_text, _new_text_for(ch, old_text, smarten))
        if why:
            unmatched.append((locate, why))
            continue
        char_fmt = []
        for r in runs:
            fmt = (r.group(1) or "", r.group(2) or "")
            char_fmt.extend([fmt] * len(_run_text(r)))
        new_text = _new_text_for(ch, old_text, smarten)
        body = _rebuild_paragraph_runs(old_text, new_text, char_fmt, ch.get("comment"),
                                       ch.get("author") or author, date, ids, com)
        first, last = runs[0].start(), runs[-1].end()
        new_para = para[:first] + body + para[last:]
        document_xml = document_xml[:m.start()] + new_para + document_xml[m.end():]
        applied.append(locate)
    return document_xml, applied, unmatched, comments

# ---- comments merge + packaging (preserve every other part byte-for-byte) --------------------------------
def _merge_comments(existing_xml, comments):
    """Return (comments_xml, landed). `landed` is False when the comments could NOT be merged.

    WHY THIS RETURNS A FLAG. The old version returned only the XML, and silently returned the
    document unchanged when it could not find a place to put the comments. The caller then wrote a
    <w:commentReference> pointing at a comment that was never added, and Word opens that file with
    "Word found unreadable content". Recovering opens the text as an unsaved Document 1, so edits
    made there do not save back to the file.

    IT PASSED EVERY CHECK. The package is still well-formed XML, so validation passes, the builder
    reports "applied: N" with no unmatched and no error, and the suite was 72/72 green throughout.
    Only Word complained. Six redlines went out that way on 2026-11-23.

    THE CASE THAT BROKE IT. An EMPTY comments part is written self-closed, as <w:comments .../>,
    with no closing tag. `"<w:comments" in existing_xml` is True for that, so the old code took the
    merge branch, and `replace("</w:comments>", ...)` then matched nothing and dropped the comment.
    Our own generated documents (docx-js) ship exactly that. A file a counterparty sent from Word
    carries a populated comments part with a real closing tag, which is why this never appeared in
    CAM work: it only bites documents WE generated.
    """
    cbits = "".join(
        '<w:comment w:id="%d" w:author="%s" w:date="%s" w:initials="%s"><w:p><w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p></w:comment>'
        % (cid, esc(author), cdate, esc(initials(author)), esc(ctext))
        for cid, author, cdate, ctext in comments)

    if existing_xml and "<w:comments" in existing_xml:
        if "</w:comments>" in existing_xml:
            return existing_xml.replace("</w:comments>", cbits + "</w:comments>"), True
        # Self-closed root: rewrite <w:comments ... /> into an open/close pair and insert there.
        m = re.search(r"<w:comments\b([^>]*?)\s*/>", existing_xml)
        if m:
            opened = "<w:comments%s>%s</w:comments>" % (m.group(1), cbits)
            return existing_xml[:m.start()] + opened + existing_xml[m.end():], True
        # A <w:comments that is neither closed nor self-closed is a shape nobody has seen. Say so
        # rather than guessing at it, and let the caller drop the reference.
        return existing_xml, False

    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:comments xmlns:w="%s">%s</w:comments>'
            % (W, cbits)), True

def _ensure_comment_wiring(ct, rels):
    if ct and "/word/comments.xml" not in ct:
        ct = ct.replace("</Types>", '<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/></Types>')
    if "comments.xml" not in rels:
        ids = [int(x) for x in re.findall(r'Id="rId(\d+)"', rels)] or [0]
        rels = rels.replace("</Relationships>", '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments" Target="comments.xml"/></Relationships>' % (max(ids) + 1))
    return ct, rels

def _inject_version_bubble(document_xml, cid):
    """Anchor a zero-length comment range at the very start of the document body (start of the first paragraph's
    content, after any pPr). Returns the document XML with the range markers + comment reference run inserted."""
    pm = re.search(r"<w:p\b[^>]*>", document_xml)
    if not pm:
        return document_xml
    insert_at = pm.end()
    ppr = re.match(r"\s*<w:pPr>.*?</w:pPr>", document_xml[insert_at:], re.S)
    if ppr:
        insert_at += ppr.end()
    marker = ('<w:commentRangeStart w:id="%d"/><w:commentRangeEnd w:id="%d"/>'
              '<w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr><w:commentReference w:id="%d"/></w:r>'
              % (cid, cid, cid))
    return document_xml[:insert_at] + marker + document_xml[insert_at:]

def _want_smarten(setting, document_xml):
    if setting is True: return True
    if setting is False: return False
    return _doc_prefers_curly(document_xml)

def build(source_path, changes, author, out_path, version_label=None, smart_quotes="auto"):
    date = now_iso()
    zin = zipfile.ZipFile(source_path, "r")
    names = zin.namelist()
    if "word/document.xml" not in names:
        raise SystemExit("Not a Word .docx (no word/document.xml): " + source_path)
    doc = zin.read("word/document.xml").decode("utf-8")
    smarten = _want_smarten(smart_quotes, doc)
    doc2, applied, unmatched, comments = apply_changes(doc, changes, author, date, smarten=smarten)
    if version_label and str(version_label).strip():
        vcid = max([c[0] for c in comments], default=0) + 1
        doc2 = _inject_version_bubble(doc2, vcid)
        comments.append((vcid, author, date, str(version_label).strip()))
    ct = zin.read("[Content_Types].xml").decode("utf-8") if "[Content_Types].xml" in names else None
    rels_name = "word/_rels/document.xml.rels"
    rels = zin.read(rels_name).decode("utf-8") if rels_name in names else '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"></Relationships>'
    comments_xml = None
    if comments:
        existing = zin.read("word/comments.xml").decode("utf-8") if "word/comments.xml" in names else None
        comments_xml, landed = _merge_comments(existing, comments)
        if landed:
            ct, rels = _ensure_comment_wiring(ct, rels)
        else:
            # BELT AND BRACES. The merge could not place the comments, so every reference now in
            # document.xml points at nothing, and Word calls that unreadable content. Strip the
            # references and ship a redline with no bubble: a missing bubble is a cosmetic loss,
            # a dangling reference is a file the client cannot open. Say so loudly, because the
            # whole failure this guards against was silent.
            doc2 = re.sub(r'<w:commentRangeStart\b[^>]*/>', '', doc2)
            doc2 = re.sub(r'<w:commentRangeEnd\b[^>]*/>', '', doc2)
            doc2 = re.sub(r'<w:r>(?:(?!</w:r>).)*?<w:commentReference\b[^>]*/>.*?</w:r>', '', doc2, flags=re.S)
            comments_xml = None
            sys.stderr.write(
                "WARNING: the comments part of this source could not be merged, so the version "
                "bubble was DROPPED and its references removed. The redline itself is complete. "
                "Report this: it means a comments-part shape nobody has seen yet.\n")
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            n = item.filename
            if n == "word/document.xml": zout.writestr(item, doc2); continue
            if n == "[Content_Types].xml" and ct is not None: zout.writestr(item, ct); continue
            if n == rels_name: zout.writestr(item, rels); continue
            if n == "word/comments.xml": continue
            zout.writestr(item, zin.read(n))  # every other part BYTE-FOR-BYTE
        if comments_xml is not None:
            zout.writestr("word/comments.xml", comments_xml)
    zin.close()
    return applied, unmatched

HTML_CSS = ("body{font:14px Georgia,serif;color:#1c1c1c;line-height:1.7;margin:0;padding:16px}"
    "ins{color:#1f6f3f;text-decoration:underline}del{color:#c0392b;text-decoration:line-through}")

def _diff_html(old_text, new_text):
    # mirror the docx redline: normalized comparison keys, original bytes emitted, char-level refinement of changes
    ot, nt = _tokens(old_text), _tokens(new_text)
    sm = difflib.SequenceMatcher(None, [_norm(t) for t in ot], [_norm(t) for t in nt], autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        o = "".join(ot[i1:i2]); nw = "".join(nt[j1:j2])
        if tag == "equal":
            out.append(esc(o))
        elif tag == "delete":
            out.append("<del>%s</del>" % esc(o))
        elif tag == "insert":
            out.append("<ins>%s</ins>" % esc(nw))
        else:
            p, s = _affix_lengths(_norm(o), _norm(nw))
            mid_o = o[p:len(o) - s]; mid_n = nw[p:len(nw) - s]
            if p:
                out.append(esc(o[:p]))
            if mid_o:
                out.append("<del>%s</del>" % esc(mid_o))
            if mid_n:
                out.append("<ins>%s</ins>" % esc(mid_n))
            if s:
                out.append(esc(o[len(o) - s:]))
    return "".join(out)

def build_html(source_path, changes, out_html, version_label=None, smart_quotes="auto"):
    zin = zipfile.ZipFile(source_path, "r")
    doc = zin.read("word/document.xml").decode("utf-8"); zin.close()
    smarten = _want_smarten(smart_quotes, doc)
    rows = []
    for ch in changes:
        insert_mode = bool(ch.get("insert_after"))
        locate = ch.get("insert_after") or ch.get("para") or ch.get("find")
        if not locate: continue
        m, para, runs, reason = _locate(doc, locate)
        if m is None or (reason and not insert_mode):
            continue
        if insert_mode:
            text = _smarten(ch.get("new", "")) if smarten else ch.get("new", "")
            rows.append("<p><ins>%s</ins></p>" % esc(text))
            continue
        old_text = _text_of(runs)
        rows.append("<p>%s</p>" % _diff_html(old_text, _new_text_for(ch, old_text, smarten)))
    # a header banner naming the version pair (same text as the docx comment bubble), so a viewer reading the
    # inline preview always knows which two versions the redline compares.
    banner = ""
    if version_label and str(version_label).strip():
        banner = ("<div style='font:12px \"Source Sans 3\",Segoe UI,Arial,sans-serif;color:#3E3A3D;"
                  "background:#eef0fb;border:1px solid #d3d6ee;border-left:4px solid #4DA14F;border-radius:8px;"
                  "padding:8px 11px;margin:0 0 12px'><b style='color:#272461'>Comparing:</b> %s</div>" % esc(str(version_label).strip()))
    body = "<h2 style='color:#272461'>Redline (word-level, formatting preserved)</h2>" + banner + ("".join(rows) or "<p>No changes.</p>")
    open(out_html, "w").write('<!doctype html><html><head><meta charset="utf-8"><style>%s</style></head><body>%s</body></html>' % (HTML_CSS, body))

def main():
    # extract the optional --version-label flag, leaving the positional args untouched
    version_label = None
    pos = []
    argv = sys.argv[1:]
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--version-label":
            version_label = argv[i + 1] if i + 1 < len(argv) else None
            i += 2; continue
        if a.startswith("--version-label="):
            version_label = a.split("=", 1)[1]
            i += 1; continue
        pos.append(a); i += 1
    src_json = pos[0] if len(pos) > 0 and pos[0] not in ("-", "") else None
    spec = json.load(open(src_json)) if src_json else json.load(sys.stdin)
    source = pos[1] if len(pos) > 1 else spec.get("source")
    out = pos[2] if len(pos) > 2 else "redline.docx"
    html_out = pos[3] if len(pos) > 3 else (out[:-5] + ".html" if out.endswith(".docx") else out + ".html")
    if not source: raise SystemExit("A source .docx is required (spec.source or argv[2]).")
    changes = list(spec.get("changes", [])) + list(spec.get("edits", []))
    author = spec.get("author") or "CAM"
    version_label = version_label or spec.get("version_label")
    smart_quotes = spec.get("smart_quotes", "auto")
    applied, unmatched = build(source, changes, author, out, version_label=version_label, smart_quotes=smart_quotes)
    build_html(source, changes, html_out, version_label=version_label, smart_quotes=smart_quotes)
    print(out); print(html_out); print("applied: %d" % len(applied))
    if unmatched:
        print("UNMATCHED (%d) - NOT applied. Each change below DID NOT HAPPEN; resolve before the redline is "
              "used or sent:" % len(unmatched))
        for locate, reason in unmatched:
            print('  - "%s"\n      %s' % (locate, reason or "no reason recorded"))

if __name__ == "__main__":
    main()
