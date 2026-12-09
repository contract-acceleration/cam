#!/usr/bin/env python3
"""
build_redline_docx.py - build a VALID tracked-changes + comments Word (.docx) from a small JSON spec.

Why this exists: hand-authoring the OOXML for tracked changes and comments is error-prone, and a single
dangling comment reference or a missing comments part makes Word declare the file "unreadable" and rebuild
it as "Document 1" (or refuse to open it). This builder emits well-formed parts every time: every comment
reference has matching comment content (author + date), and the content-types / relationships declare the
comments part. Standard library only (zipfile, json), so it runs anywhere Python 3 does.

INPUT (JSON, via argv[1] path or stdin):
{
  "title":  "P2P Speaking Contract - FFR - CAM Redline",   # optional (core title)
  "author": "CAM - per FFR guardrails",                      # default author for changes + comments
  "paragraphs": [
    {
      "style": "Heading1",            # optional: Heading1 | Heading2 | Title | null
      "runs": [
        {"text": "The following outlines "},
        {"text": "the agreement", "del": true},
        {"text": "the binding agreement", "ins": true},
        {"text": " between the parties",
         "comment": {"text": "Confirm the full legal name of the contracting entity.",
                     "author": "CAM - per FFR guardrails"}}   # comment anchors on THIS run
      ]
    }
  ]
}
Notes: a run may be ins OR del (not both); a run may also carry a comment. Never use an em-dash anywhere.

OUTPUT: a .docx at argv[2] (default "redline.docx").

USAGE:  python3 build_redline_docx.py spec.json out.docx
"""
import sys, json, zipfile, datetime, html

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)

def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def initials(name):
    parts = [p for p in str(name or "").replace("-", " ").split() if p]
    return "".join(p[0] for p in parts[:3]).upper() or "CAM"

def run_xml(text, ins=False, del_=False):
    """A plain <w:r> (used inside w:ins/w:del or bare)."""
    tag = "w:delText" if del_ else "w:t"
    return '<w:r><%s xml:space="preserve">%s</%s></w:r>' % (tag, esc(text), tag)

def build_document(spec):
    author_default = spec.get("author") or "CAM"
    date = now_iso()
    change_id = 1          # shared id space for w:ins / w:del
    comment_id = 0         # comment ids (must match comments.xml)
    comments = []          # (id, author, date, text)
    body_parts = []

    for para in spec.get("paragraphs", []):
        style = para.get("style")
        ppr = ('<w:pPr><w:pStyle w:val="%s"/></w:pPr>' % esc(style)) if style else ""
        inner = []
        for r in para.get("runs", []):
            text = r.get("text", "")
            ins = bool(r.get("ins"))
            deld = bool(r.get("del"))
            cmt = r.get("comment")
            cid = None
            if cmt and str(cmt.get("text", "")).strip():
                comment_id += 1
                cid = comment_id
                comments.append((cid, cmt.get("author") or author_default, date, cmt.get("text")))
                inner.append('<w:commentRangeStart w:id="%d"/>' % cid)
            if ins:
                inner.append('<w:ins w:id="%d" w:author="%s" w:date="%s">%s</w:ins>'
                             % (change_id, esc(author_default), date, run_xml(text)))
                change_id += 1
            elif deld:
                inner.append('<w:del w:id="%d" w:author="%s" w:date="%s">%s</w:del>'
                             % (change_id, esc(author_default), date, run_xml(text, del_=True)))
                change_id += 1
            else:
                inner.append(run_xml(text))
            if cid is not None:
                inner.append('<w:commentRangeEnd w:id="%d"/>' % cid)
                inner.append('<w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr>'
                             '<w:commentReference w:id="%d"/></w:r>' % cid)
        body_parts.append("<w:p>%s%s</w:p>" % (ppr, "".join(inner)))

    sect = '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>'
    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="%s"><w:body>%s%s</w:body></w:document>'
                % (W, "".join(body_parts) or "<w:p/>", sect))

    if comments:
        cbits = []
        for cid, author, cdate, ctext in comments:
            cbits.append('<w:comment w:id="%d" w:author="%s" w:date="%s" w:initials="%s">'
                         '<w:p><w:pPr><w:pStyle w:val="CommentText"/></w:pPr>'
                         '<w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr><w:annotationRef/></w:r>'
                         '<w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p></w:comment>'
                         % (cid, esc(author), cdate, esc(initials(author)), esc(ctext)))
        comments_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                        '<w:comments xmlns:w="%s">%s</w:comments>' % (W, "".join(cbits)))
    else:
        comments_xml = None
    return document, comments_xml

STYLES_XML = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:styles xmlns:w="%s">'
    '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault></w:docDefaults>'
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
    '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:rPr><w:b/><w:sz w:val="40"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:rPr><w:b/><w:sz w:val="30"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:rPr><w:b/><w:sz w:val="26"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="CommentText"><w:name w:val="annotation text"/></w:style>'
    '<w:style w:type="character" w:styleId="CommentReference"><w:name w:val="annotation reference"/><w:rPr><w:sz w:val="16"/></w:rPr></w:style>'
    '</w:styles>' % W)

def content_types(has_comments):
    parts = [
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>',
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>',
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
    ]
    if has_comments:
        parts.append('<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/>')
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">%s</Types>' % "".join(parts)

ROOT_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
    '</Relationships>')

def doc_rels(has_comments):
    rels = ['<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>']
    if has_comments:
        rels.append('<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments" Target="comments.xml"/>')
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % "".join(rels)

def core_props(title):
    d = now_iso()
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        '<dc:title>%s</dc:title><dc:creator>CAM</dc:creator>'
        '<dcterms:created xsi:type="dcterms:W3CDTF">%s</dcterms:created>'
        '<dcterms:modified xsi:type="dcterms:W3CDTF">%s</dcterms:modified>'
        '</cp:coreProperties>' % (esc(title or "CAM Redline"), d, d))

HTML_CSS = ("body{font:14px Georgia,serif;color:#1c1c1c;line-height:1.6;margin:0;padding:16px}"
    "h1{font-size:19px;margin:0 0 4px;color:#272461}h2{font-size:15px;margin:20px 0 6px;border-bottom:1px solid #e6e8e4;padding-bottom:3px;color:#272461}"
    "h3{font-size:14px;margin:2px 0 14px;color:#808285;font-weight:400}p{margin:0 0 10px}"
    "ins{color:#1f6f3f;text-decoration:underline}del{color:#c0392b;text-decoration:line-through}"
    "sup{color:#c9a227;font-weight:700;font-size:10px}.cmts{margin-top:24px;border-top:2px solid #272461;padding-top:10px;font:12px system-ui,sans-serif}"
    ".cmts h4{color:#272461;margin:0 0 6px}.cmts p{margin:0 0 7px;padding-left:9px;border-left:2px solid #e6e8e4}")

def build_html(spec):
    """Full-document HTML preview from the SAME spec as the .docx (so they never diverge)."""
    cid = 0
    comments = []
    body = ['<h1>%s</h1>' % esc(spec.get("title") or "CAM Redline")]
    for para in spec.get("paragraphs", []):
        style = (para.get("style") or "").lower()
        tag = "h2" if style in ("heading1", "title") else ("h3" if style == "heading2" else "p")
        bits = []
        for r in para.get("runs", []):
            t = esc(r.get("text", ""))
            if r.get("ins"): t = "<ins>%s</ins>" % t
            elif r.get("del"): t = "<del>%s</del>" % t
            bits.append(t)
            c = r.get("comment")
            if c and str(c.get("text", "")).strip():
                cid += 1
                comments.append((cid, c.get("author") or spec.get("author") or "CAM", c.get("text")))
                bits.append('<sup>%d</sup>' % cid)
        body.append("<%s>%s</%s>" % (tag, "".join(bits) or "&nbsp;", tag))
    if comments:
        body.append('<div class="cmts"><h4>Comments</h4>' + "".join(
            '<p><b>%d.</b> %s <i>(%s)</i></p>' % (i, esc(txt), esc(auth)) for (i, auth, txt) in comments) + '</div>')
    return ('<!doctype html><html><head><meta charset="utf-8"><style>%s</style></head><body>%s</body></html>'
            % (HTML_CSS, "".join(body)))

def build(spec, out_path):
    document, comments_xml = build_document(spec)
    has_comments = comments_xml is not None
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types(has_comments))
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("docProps/core.xml", core_props(spec.get("title")))
        z.writestr("word/_rels/document.xml.rels", doc_rels(has_comments))
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml", STYLES_XML)
        if has_comments:
            z.writestr("word/comments.xml", comments_xml)
    return out_path

def main():
    src = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] not in ("-", "") else None
    out = sys.argv[2] if len(sys.argv) > 2 else "redline.docx"
    html_out = sys.argv[3] if len(sys.argv) > 3 else (out[:-5] + ".html" if out.endswith(".docx") else out + ".html")
    spec = json.load(open(src)) if src else json.load(sys.stdin)
    build(spec, out)                      # the Word file (put_document -> refs.redlineDocx)
    open(html_out, "w").write(build_html(spec))  # matching full-document HTML preview (-> refs.redline)
    print(out)
    print(html_out)

if __name__ == "__main__":
    main()
