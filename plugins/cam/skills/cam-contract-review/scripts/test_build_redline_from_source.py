#!/usr/bin/env python3
"""
Test for build_redline_from_source.py (F2).

Three fixtures, and the second one exists because of a specific failure:

  1. A hand-built fixture with live numbering, a mixed-formatting paragraph, and a cross-reference field.
  2. A WORD-SAVED-STYLE fixture: every run stamped with the revision-save attributes Word actually writes
     (w:rsidR, w:rsidRPr), a <w:proofErr/> sitting between two runs, and a paragraph inside a table cell.
     Fixture 1 is hand-written and its runs are bare, which is why a suite passing 18/18 could still miss a
     bug that made the builder useless against every real document: on 2026-09-28 a counterparty draft held
     227 attributed runs and no bare ones, and all 14 changes came back UNMATCHED. A check that cannot fail
     is not a check, so this fixture is built to be the one that fails when that regression returns.
  3. A typography fixture, where the only differences are cosmetic and must produce no marks.

Run:  python3 test_build_redline_from_source.py
"""
import os, sys, json, zipfile, tempfile, subprocess, re
import xml.dom.minidom as minidom

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDER = os.path.join(HERE, "build_redline_from_source.py")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

CT_MIN = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
RELS = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'

def make_fixture(path):
    CT = CT_MIN.replace("</Types>",
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/></Types>')
    DRELS = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>'
    STYLES = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="%s"><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style></w:styles>' % W
    NUM = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering xmlns:w="%s"><w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%%1."/></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>' % W
    DOC = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s"><w:body>'
           '<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr><w:r><w:t xml:space="preserve">Term of Agreement</w:t></w:r></w:p>'
           '<w:p><w:r><w:t xml:space="preserve">The initial term shall be </w:t></w:r><w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">five (5)</w:t></w:r><w:r><w:t xml:space="preserve"> years from the Effective Date, and the parties agree to negotiate in good faith.</w:t></w:r></w:p>'
           '<w:p><w:r><w:t xml:space="preserve">Either Party may terminate this Agreement.</w:t></w:r></w:p>'
           '<w:p><w:r><w:t xml:space="preserve">Renewal is governed by </w:t></w:r><w:fldSimple w:instr=" REF _Ref99 \\h "><w:r><w:t xml:space="preserve">Section 4.2</w:t></w:r></w:fldSimple><w:r><w:t xml:space="preserve">.</w:t></w:r></w:p>'
           '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/></w:sectPr></w:body></w:document>') % W
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT); z.writestr("_rels/.rels", RELS); z.writestr("word/_rels/document.xml.rels", DRELS)
        z.writestr("word/document.xml", DOC); z.writestr("word/styles.xml", STYLES); z.writestr("word/numbering.xml", NUM)

def make_word_fixture(path):
    """What Word actually writes: rsid attributes on the paragraph and on every run, a proofErr between two
    runs, live numbering, and a paragraph inside a table cell. No bare <w:r> anywhere in the body."""
    CT = CT_MIN.replace("</Types>",
        '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/></Types>')
    DRELS = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>'
    NUM = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering xmlns:w="%s"><w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%%1."/></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>' % W
    NUMPR = '<w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>'
    DOC = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s"><w:body>'
           # a numbered clause, every run stamped, with a proofErr sitting between two of them
           '<w:p w:rsidR="00A12B4C" w:rsidRDefault="00A12B4C" w:rsidP="00B27F31">%s'
           '<w:r w:rsidR="00A12B4C"><w:t xml:space="preserve">Consultant shall indemnify the Company for </w:t></w:r>'
           '<w:proofErr w:type="spellStart"/>'
           '<w:r w:rsidRPr="00C31A09"><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">any and all</w:t></w:r>'
           '<w:proofErr w:type="spellEnd"/>'
           '<w:r w:rsidR="00A12B4C"><w:t xml:space="preserve"> claims arising from the Services.</w:t></w:r></w:p>'
           # a second numbered clause, so an insert_after has somewhere to land in the middle of a list
           '<w:p w:rsidR="00A12B4C" w:rsidRDefault="00A12B4C">%s'
           '<w:r w:rsidR="00A12B4C"><w:t xml:space="preserve">Governing law is the State of Florida.</w:t></w:r></w:p>'
           # a paragraph inside a table cell: the blank notice address that nobody had tried to edit
           '<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/></w:tblPr><w:tblGrid><w:gridCol w:w="4675"/></w:tblGrid>'
           '<w:tr w:rsidR="00A12B4C"><w:tc><w:tcPr><w:tcW w:w="4675" w:type="dxa"/></w:tcPr>'
           '<w:p w:rsidR="00A12B4C" w:rsidRDefault="00A12B4C">'
           '<w:r w:rsidR="00A12B4C"><w:t xml:space="preserve">Notice email: to be supplied.</w:t></w:r></w:p>'
           '</w:tc></w:tr></w:tbl>'
           # a field paragraph, to check the UNMATCHED reason names the field rather than guessing
           '<w:p w:rsidR="00A12B4C"><w:r w:rsidR="00A12B4C"><w:t xml:space="preserve">Renewal is governed by </w:t></w:r>'
           '<w:fldSimple w:instr=" REF _Ref99 \\h "><w:r w:rsidR="00A12B4C"><w:t xml:space="preserve">Section 4.2</w:t></w:r></w:fldSimple>'
           '<w:r w:rsidR="00A12B4C"><w:t xml:space="preserve">.</w:t></w:r></w:p>'
           '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/></w:sectPr></w:body></w:document>') % (W, NUMPR, NUMPR)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT); z.writestr("_rels/.rels", RELS)
        z.writestr("word/_rels/document.xml.rels", DRELS)
        z.writestr("word/document.xml", DOC); z.writestr("word/numbering.xml", NUM)

def make_typo_fixture(path):
    # a paragraph whose ONLY differences from the intended text are cosmetic typography: curly double quotes,
    # a curly apostrophe, and a non-breaking space. Normalizing these for comparison must yield zero marks.
    orig = "The “Company’s rights” are reserved."
    DOC = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s"><w:body>'
           '<w:p><w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p>'
           '<w:p><w:r><w:t xml:space="preserve">The Company shall provide the Services with care.</w:t></w:r></w:p>'
           '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/></w:sectPr></w:body></w:document>') % (W, orig)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT_MIN); z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml", DOC)


def make_manual_fixture(path):
    """MANUAL clause numbering, which is how most landlord and law-firm forms are written: the label,
    the tab after it, and the clause text are THREE SEPARATE RUNS, and some runs carry a tab or a
    lastRenderedPageBreak alongside their text. Taken from the Irvine Company consent form
    (44f265897e557a66ff70d8d59aec9170), where the builder reported 16/16 applied and 0 unmatched
    while deleting clause labels and duplicating tabs."""
    DOC = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s"><w:body>'
           # label run, TAB-ONLY run, text run. The tab run has its own rPr, which is what the
           # lazy rPr group backtracked across.
           '<w:p><w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">1.</w:t></w:r>'
           '<w:r><w:rPr><w:b/></w:rPr><w:tab/></w:r>'
           '<w:r><w:rPr><w:i/></w:rPr><w:t xml:space="preserve">The sublease agreement dated as of January 1, 2025 is approved.</w:t></w:r></w:p>'
           # a run carrying a TAB AND TEXT together: invisible to a pattern that wants w:t straight
           # after the rPr, so its text read as "not found" although it is plainly there.
           '<w:p><w:r><w:t xml:space="preserve">A.</w:t></w:r>'
           '<w:r><w:rPr/><w:tab/><w:t xml:space="preserve">For valuable consideration Tenant agrees.</w:t></w:r></w:p>'
           # a run carrying a page-break marker and text: same shape, different inert element.
           '<w:p><w:r><w:t xml:space="preserve">B.</w:t></w:r><w:r><w:tab/></w:r>'
           '<w:r><w:rPr/><w:lastRenderedPageBreak/><w:t xml:space="preserve">Landlord reserves all remedies.</w:t></w:r></w:p>'
           '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/></w:sectPr></w:body></w:document>') % W
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT_MIN); z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml", DOC)

def make_break_fixture(path):
    """LINE BREAKS and a HYPERLINK, the three shapes that defeated the builder on NLP Logix's four
    state employee handbooks (CO, FL, MN, TX) on 2026-10-28. Documents converted from another format
    are full of this: a "heading" typed with Shift+Enter rather than styled, and a live link in the
    middle of a sentence.

      P1  a break as its own run, between two text runs      -> used to report RUNS NOT ADJACENT
      P2  a break INSIDE a run, with text after it           -> used to be INVISIBLE, the costly one
      P3  a hyperlink mid-sentence                           -> used to refuse the whole paragraph

    P2 is the one that matters. The run holding the break was not a "simple" run, so the text after
    the break was not in the paragraph text the builder diffed against. A `new` written from what a
    reader sees therefore diffed against HALF the paragraph, and the second half came back as an
    INSERTION sitting beside the original it duplicated, reported as applied. Nobody was told.
    """
    DOC = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<w:document xmlns:w="%s" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>'
           # P1: <w:r><w:br/></w:r> standing between two text runs
           '<w:p><w:r w:rsidR="00A12B4C"><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">Paid Sick Leave</w:t></w:r>'
           '<w:r w:rsidR="00A12B4C"><w:br/></w:r>'
           '<w:r w:rsidR="00A12B4C"><w:t xml:space="preserve">Employees accrue one hour for every 30 hours worked.</w:t></w:r></w:p>'
           # P2: the break lives INSIDE the second run, carrying text after it
           '<w:p><w:r w:rsidR="00A12B4C"><w:t xml:space="preserve">Benefits begin on the 30th day.</w:t></w:r>'
           '<w:r w:rsidR="00A12B4C"><w:br/><w:t xml:space="preserve">Coverage is subject to the plan documents.</w:t></w:r></w:p>'
           # P3: a hyperlink between two ordinary runs
           '<w:p><w:r w:rsidR="00A12B4C"><w:t xml:space="preserve">The current fee is $1,100 and is posted at </w:t></w:r>'
           '<w:hyperlink r:id="rId7"><w:r w:rsidR="00A12B4C"><w:rPr><w:rStyle w:val="Hyperlink"/></w:rPr>'
           '<w:t xml:space="preserve">advoslegal.com</w:t></w:r></w:hyperlink>'
           '<w:r w:rsidR="00A12B4C"><w:t xml:space="preserve"> for reference.</w:t></w:r></w:p>'
           '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/></w:sectPr></w:body></w:document>') % W
    DRELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId7" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"'
             ' Target="https://advoslegal.com/fees" TargetMode="External"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT_MIN); z.writestr("_rels/.rels", RELS)
        z.writestr("word/_rels/document.xml.rels", DRELS)
        z.writestr("word/document.xml", DOC)

def make_commented_fixture(path, n_comments=11):
    """A source that ALREADY CARRIES COMMENTS, which is the case the suite had no fixture for.

    Every comments test before this one started from a document with no comments part, or with an
    empty self-closed one. Both of those exercise the branch that CREATES the part. Neither
    exercises the branch that has to live alongside somebody else's comments, and that is where
    both 2026-12-08 failures were:

      with --version-label     the label took w:id="1", which is also the id of the client's
                               second comment: two <w:comment w:id="1"> and two
                               commentRangeStart w:id="1".
      without --version-label  word/comments.xml was dropped from the package altogether while
                               document.xml kept all eleven commentReference markers.

    Modelled on the Riverside LOI (VIN 1.01.01), whose source carried comments 0 to 10 and the
    commentsExtended, commentsIds and commentsExtensible parts that go with them. Those three are
    included deliberately: they are what makes a dropped comments.xml a dangling reference rather
    than a tidy absence.
    """
    ids = list(range(n_comments))
    anchored = "".join(
        '<w:commentRangeStart w:id="%d"/><w:r><w:t xml:space="preserve">Clause %d stands as drafted.</w:t></w:r>'
        '<w:commentRangeEnd w:id="%d"/><w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr>'
        '<w:commentReference w:id="%d"/></w:r>' % (i, i, i, i) for i in ids)
    DOC = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s"><w:body>'
           '<w:p><w:r><w:t xml:space="preserve">The Company shall pay the Fee within thirty days.</w:t></w:r></w:p>'
           '<w:p>%s</w:p>'
           '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/></w:sectPr></w:body></w:document>') % (W, anchored)
    COMMENTS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:comments xmlns:w="%s">%s</w:comments>'
                % (W, "".join(
                    '<w:comment w:id="%d" w:author="Counterparty" w:date="2026-11-02T00:00:00Z" w:initials="CP">'
                    '<w:p><w:r><w:t xml:space="preserve">Source comment %d.</w:t></w:r></w:p></w:comment>'
                    % (i, i) for i in ids)))
    CT = CT_MIN.replace("</Types>",
        '<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/></Types>')
    DRELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments" Target="comments.xml"/>'
             '</Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT); z.writestr("_rels/.rels", RELS)
        z.writestr("word/_rels/document.xml.rels", DRELS)
        z.writestr("word/document.xml", DOC)
        z.writestr("word/comments.xml", COMMENTS)
        # The three parts that turn a missing comments.xml into a dangling reference.
        z.writestr("word/commentsExtended.xml", '<?xml version="1.0"?><w15:commentsEx xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml"/>')
        z.writestr("word/commentsIds.xml", '<?xml version="1.0"?><w16cid:commentsIds xmlns:w16cid="http://schemas.microsoft.com/office/word/2016/wordml/cid"/>')

def comment_ids_in(xml):
    """Every w:id on a <w:comment> element, in order, so duplicates are visible."""
    return [int(n) for n in re.findall(r'<w:comment\b[^>]*\bw:id="(\d+)"', xml)]

def referenced_ids_in(doc):
    return {int(n) for n in re.findall(r'<w:commentReference\b[^>]*\bw:id="(\d+)"', doc)}

def part_of(docx_path, part="word/document.xml"):
    """A part's text, or "" when the build produced no file at all.

    WHY THIS IS NOT A DIRECT ZipFile READ. A check that RAISES reports nothing, and every check
    after it in the suite never runs. That is at its worst during a break test, where the whole
    point is to watch a specific check go red: a traceback there looks like silence, and silence
    is easy to read as "nothing to see". Returning "" instead turns a missing output into a row
    of honest FAILs that name themselves.

    Found on 2026-12-22, when the pre-fix builder was run against the new runs-in-spec fixture:
    it exits non-zero and writes no .docx, and the suite stopped dead at check 96 of 100.
    """
    try:
        return zipfile.ZipFile(docx_path).read(part).decode("utf-8")
    except Exception:
        return ""

def names_of(docx_path):
    try:
        return zipfile.ZipFile(docx_path).namelist()
    except Exception:
        return []

def para_with(doc, needle):
    """The single <w:p> element containing `needle`. A check about one paragraph must be scoped to it: several
    of these checks passed against the broken builder purely because an UNTOUCHED paragraph elsewhere in the
    document happened to contain the string being looked for."""
    for m in re.finditer(r"<w:p\b.*?</w:p>", doc, re.S):
        if needle in re.sub(r"<[^>]+>", "", m.group(0)):
            return m.group(0)
    return ""

def run_builder(args):
    p = subprocess.run([sys.executable, BUILDER] + args, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr

def main():
    tmp = tempfile.mkdtemp()
    checks = {}

    # ---------- fixture 1: hand-built, bare runs ----------
    fx = os.path.join(tmp, "fixture.docx"); out = os.path.join(tmp, "out.docx"); html = os.path.join(tmp, "out.html")
    ch = os.path.join(tmp, "changes.json")
    make_fixture(fx)
    VERSION_LABEL = "CAM's 2026-09-23 redline vs. original 2026-09-21"
    json.dump({"source": fx, "author": "CAM - per FFR guardrails",
               "changes": [{"para": "The initial term shall be",
                            "new": "The initial term shall be seven (7) years from the Effective Date, and the parties agree to negotiate in good faith.",
                            "comment": {"text": "Countered 5yr to 7yr."}},
                           {"para": "Either Party may terminate",
                            "new": "Either Party's designee may terminate this Agreement."}]}, open(ch, "w"))
    rc, _ = run_builder([ch, fx, out, html, "--version-label", VERSION_LABEL])
    if rc != 0:
        print("builder failed on fixture 1"); sys.exit(1)

    fxz, oz = zipfile.ZipFile(fx), zipfile.ZipFile(out)
    doc = oz.read("word/document.xml").decode()
    comments_xml = oz.read("word/comments.xml").decode() if "word/comments.xml" in oz.namelist() else ""

    checks.update({
        "numbering.xml byte-identical": fxz.read("word/numbering.xml") == oz.read("word/numbering.xml"),
        "styles.xml byte-identical": fxz.read("word/styles.xml") == oz.read("word/styles.xml"),
        "numPr preserved": "<w:numPr>" in doc and "</w:numPr>" in doc,
        "cross-reference field preserved": "w:fldSimple" in doc and "REF _Ref99" in doc,
        "word-level delete 'five'": ">five</w:delText>" in doc,
        "word-level insert 'seven'": ">seven</w:t></w:r></w:ins>" in doc,
        "char-level delete only '5' (parens preserved)": ">5</w:delText>" in doc and ">(5)</w:delText>" not in doc,
        "char-level insert only '7' (parens preserved)": ">7</w:t></w:r></w:ins>" in doc and ">(7)</w:t></w:r></w:ins>" not in doc,
        "bold formatting carried onto the change": re.search(r'<w:del[^>]*><w:r><w:rPr><w:b/></w:rPr><w:delText[^>]*>five<', doc) is not None,
        "unchanged tail NOT re-marked": "good faith" in doc and "good faith</w:delText>" not in doc and "good faith</w:t></w:r></w:ins>" not in doc,
        "char-level: 'Party' left unmarked": "Party" in doc and ">Party</w:delText>" not in doc,
        "char-level: only added chars inserted after Party": "designee</w:t></w:r></w:ins>" in doc,
        "comment anchored on the change": "commentReference" in doc and "word/comments.xml" in oz.namelist(),
        "version-label comment present in comments.xml": "redline vs. original 2026-09-21" in comments_xml,
        "version bubble anchored at body start": doc.count("commentRangeStart") >= 2,
    })

    # ---------- fixture 2: WORD-SAVED runs (rsid attributes, proofErr, table cell, insert_after) ----------
    wfx = os.path.join(tmp, "word.docx"); wout = os.path.join(tmp, "word_out.docx")
    whtml = os.path.join(tmp, "word_out.html"); wch = os.path.join(tmp, "word_changes.json")
    make_word_fixture(wfx)
    wsrc = zipfile.ZipFile(wfx).read("word/document.xml").decode()
    checks["fixture 2 really has NO bare runs (the bug's precondition)"] = "<w:r>" not in wsrc and wsrc.count("<w:r ") >= 5

    json.dump({"source": wfx, "author": "ADVOS",
               "changes": [
                   {"para": "Consultant shall indemnify the Company",
                    "new": "Consultant shall indemnify the Company for any and all third-party claims arising from the Services."},
                   {"para": "Notice email: to be supplied",
                    "new": "Notice email: legal@mdabstract.com."},
                   {"insert_after": "Governing law is the State of Florida",
                    "new": "Neither Party's officers, directors or employees shall bear personal liability under this Agreement.",
                    "comment": {"text": "Personal-liability bar, as its own clause."}},
                   {"para": "Renewal is governed by",
                    "new": "Renewal is governed by Section 4.2 as amended."},
                   {"para": "This sentence is nowhere in the document",
                    "new": "irrelevant"},
               ]}, open(wch, "w"))
    rc, wlog = run_builder([wch, wfx, wout, whtml])
    if rc != 0:
        print("builder failed on fixture 2:\n" + wlog); sys.exit(1)
    wdoc = zipfile.ZipFile(wout).read("word/document.xml").decode()

    indem = para_with(wdoc, "Consultant shall indemnify")
    checks.update({
        # THE REGRESSION. Before 2026-09-28 every one of these came back UNMATCHED.
        "rsid runs are matched at all": "applied: 3" in wlog,
        "rsid: word-level insert landed": ">third-party </w:t></w:r></w:ins>" in indem,
        "rsid: run attributes carried onto unchanged text": 'w:rsidR="00A12B4C"' in indem and "<w:ins " in indem,
        "rsid: bold run's rPr survived the rebuild": "<w:b/>" in indem and 'w:rsidRPr="00C31A09"' in indem,
        "rsid: unchanged text NOT re-marked": "any and all" in indem and "any and all</w:delText>" not in indem,
        "proofErr dropped from the rebuilt paragraph only":
            "<w:proofErr" not in indem and wdoc.count("<w:proofErr") == wsrc.count("<w:proofErr") - 2,

        # table cell
        "table cell paragraph was edited": "legal@mdabstract.com</w:t></w:r></w:ins>" in wdoc,
        "table structure survived": "<w:tbl>" in wdoc and "<w:tc>" in wdoc and "</w:tbl>" in wdoc,

        # insert_after
        "insert_after added ONE new paragraph": wdoc.count("<w:p>") + wdoc.count("<w:p ") == wsrc.count("<w:p>") + wsrc.count("<w:p ") + 1,
        "inserted paragraph copied the numbering": wdoc.count("<w:numPr>") == wsrc.count("<w:numPr>") + 1,
        "inserted paragraph MARK is marked inserted": re.search(r"<w:pPr>.*?<w:rPr><w:ins ", wdoc, re.S) is not None,
        "inserted paragraph text is an insertion": "personal liability under this Agreement." in wdoc and "<w:ins " in wdoc,

        # specific UNMATCHED reasons (item 3): the message must name the cause, not guess at one
        "UNMATCHED names the FIELD, not 'multi-run'": "FIELD PRESENT" in wlog and "w:fldSimple" in wlog,
        "UNMATCHED names TEXT NOT FOUND separately": "TEXT NOT FOUND" in wlog,
        "UNMATCHED no longer says 'multi-run/field paragraph'": "multi-run/field paragraph" not in wlog,
        "the field paragraph was left untouched": "REF _Ref99" in wdoc and "as amended" not in wdoc,
    })

    # ---------- fixture 3: typography ----------
    tfx = os.path.join(tmp, "typo.docx"); tout = os.path.join(tmp, "typo_out.docx")
    thtml = os.path.join(tmp, "typo_out.html"); tch = os.path.join(tmp, "typo_changes.json")
    make_typo_fixture(tfx)
    json.dump({"source": tfx, "author": "CAM",
               "changes": [{"para": "Company’s rights", "new": 'The "Company\'s rights" are reserved.'},
                           {"para": "shall provide the Services",
                            "new": "The Company shall provide the Services with the Client's prior written consent."}]},
              open(tch, "w"))
    rc, _ = run_builder([tch, tfx, tout, thtml])
    if rc != 0:
        print("builder failed on fixture 3"); sys.exit(1)
    tdoc = zipfile.ZipFile(tout).read("word/document.xml").decode()

    tp1 = para_with(tdoc, "rights"); tp2 = para_with(tdoc, "provide the Services")
    checks.update({
        "typo-only difference yields NO delete": "<w:del " not in tp1 and "<w:delText" not in tp1,
        "typo-only difference yields NO insert": "<w:ins " not in tp1,
        "typo-only paragraph still reads as the original": "Company’s rights” are" in tp1,
        # item 6a: a straight apostrophe typed in the replacement must go IN as the curly one the document uses
        "replacement text adopts the document's curly apostrophe": "Client’s" in tp2,
        "replacement text did not insert a straight apostrophe": "Client's" not in tp2,
    })

    try:
        minidom.parseString(oz.read("word/document.xml")); minidom.parseString(oz.read("word/comments.xml"))
        minidom.parseString(wdoc.encode()); minidom.parseString(tdoc.encode())
        checks["output is valid Word XML"] = True
    except Exception as e:
        checks["output is valid Word XML"] = False; print("XML error:", e)

    # ---------- fixture 4: MANUALLY numbered clauses (labels, tabs, page-break markers) ----------
    mfx = os.path.join(tmp, "manual.docx"); mout = os.path.join(tmp, "manual_out.docx")
    mhtml = os.path.join(tmp, "manual_out.html"); mch = os.path.join(tmp, "manual_changes.json")
    make_manual_fixture(mfx)
    json.dump({"source": mfx, "author": "ADVOS",
               "changes": [
                   # written the RIGHT way: the label and its tab are part of the paragraph, so the
                   # replacement carries them
                   {"para": "The sublease agreement dated",
                    "new": "1.\tThe Amended and Restated Sublease Agreement dated as of January 1, 2025 is approved."},
                   {"para": "For valuable consideration",
                    "new": "A.\tFor valuable consideration Tenant and Subtenant agree."},
                   {"para": "Landlord reserves all remedies",
                    "new": "B.\tLandlord reserves all remedies at law and in equity."},
               ]}, open(mch, "w"))
    mrc, mlog = run_builder([mch, mfx, mout, mhtml])
    mdoc = zipfile.ZipFile(mout).read("word/document.xml").decode() if mrc == 0 else ""

    p1 = para_with(mdoc, "Sublease Agreement")
    p2 = para_with(mdoc, "For valuable consideration")
    p3 = para_with(mdoc, "Landlord reserves")

    def visible(para):
        """Text as a reader sees it after ACCEPTING the changes: deletions gone, insertions kept."""
        body = re.sub(r"<w:del\b.*?</w:del>", "", para, flags=re.S)
        return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", body))

    # the same change written the way a reader naturally writes it: clause only, no label. The
    # builder must REFUSE rather than silently delete the numbering.
    mch2 = os.path.join(tmp, "manual_nolabel.json"); mout2 = os.path.join(tmp, "manual_out2.docx")
    json.dump({"source": mfx, "author": "ADVOS",
               "changes": [{"para": "For valuable consideration",
                            "new": "For valuable consideration Tenant and Subtenant agree."}]},
              open(mch2, "w"))
    mrc2, mlog2 = run_builder([mch2, mfx, mout2, os.path.join(tmp, "o2.html")])
    doc2 = zipfile.ZipFile(mout2).read("word/document.xml").decode() if mrc2 == 0 else ""
    p2_nolabel = para_with(doc2, "For valuable consideration")

    checks.update({
        "manual: a replacement that drops the clause label is REFUSED":
            "CLAUSE LABEL WOULD BE DELETED" in mlog2,
        "manual: ...and names the label": '"A."' in mlog2,
        "manual: ...and the document is left untouched rather than half-marked":
            ">A.</w:delText>" not in p2_nolabel and "<w:del " not in p2_nolabel,
        "manual: builder ran": mrc == 0,
        # 1. the label is not collateral damage, and the tab is not duplicated
        "manual: clause label '1.' survives": ">1.</w:t>" in p1 and ">1.</w:delText>" not in p1,
        "manual: exactly ONE tab remains in that clause": p1.count("<w:tab/>") == 1,
        "manual: the change itself was made": "Amended and Restated" in visible(p1),
        # 2. a run holding <w:tab/> AND text is findable
        "manual: tab-plus-text run is located, not reported missing":
            "UNMATCHED" not in mlog.upper() or "For valuable" not in mlog,
        "manual: label 'A.' survives": ">A.</w:t>" in p2 and ">A.</w:delText>" not in p2,
        "manual: its change was made": "Subtenant" in visible(p2),
        # 3. the same for a lastRenderedPageBreak marker
        "manual: page-break-plus-text run is located": "at law and in equity" in visible(p3),
        "manual: label 'B.' survives": ">B.</w:t>" in p3 and ">B.</w:delText>" not in p3,
        # 4. no tab may be duplicated ANYWHERE by a rewrite that splits a run
        # three tabs in, three tabs out. A rewrite that splits a run used to repeat the tab it
        # had swallowed once per piece, so this is the assertion that pins the original defect.
        "manual: no tab duplicated anywhere in the document":
            mdoc.count("<w:tab/>") == 3,
        # 5. the builder's own report must not claim success it did not have
        "manual: nothing reported UNMATCHED": "UNMATCHED" not in mlog.upper(),
    })

    # ---------- fixture 4: LINE BREAKS and a HYPERLINK (NLP Logix handbooks, 2026-10-28) ----------
    bfx = os.path.join(tmp, "breaks.docx"); bout = os.path.join(tmp, "breaks_out.docx")
    bhtml = os.path.join(tmp, "breaks_out.html"); bch = os.path.join(tmp, "breaks_changes.json")
    make_break_fixture(bfx)
    json.dump({"source": bfx, "author": "ADVOS",
               "changes": [
                   # P1: edit across a break that stands as its own run
                   {"para": "Employees accrue one hour",
                    "new": "Paid Sick Leave Employees accrue one hour for every 40 hours worked."},
                   # P2: THE SILENT ONE. The `new` is written from what a reader sees, both sentences.
                   {"para": "Benefits begin on the 30th day",
                    "new": "Benefits begin on the 60th day. Coverage is subject to the plan documents."},
                   # P3: strike a figure in a paragraph that carries a live link, leaving the link alone
                   {"para": "The current fee is", "find": "$1,100 and ", "to": ""},
               ]}, open(bch, "w"))
    brc, blog = run_builder([bch, bfx, bout, bhtml])
    bdoc = zipfile.ZipFile(bout).read("word/document.xml").decode() if os.path.exists(bout) else ""
    bp1 = para_with(bdoc, "accrue one hour")
    bp2 = para_with(bdoc, "Benefits begin")
    bp3 = para_with(bdoc, "is posted at")
    def deleted(para):
        """Everything this redline marks as struck through, as plain text."""
        return "".join(re.findall(r"<w:delText[^>]*>([^<]*)</w:delText>", para))
    bsrc_rels = zipfile.ZipFile(bfx).read("word/_rels/document.xml.rels")
    bout_rels = zipfile.ZipFile(bout).read("word/_rels/document.xml.rels") if os.path.exists(bout) else b""

    checks.update({
        "breaks: builder ran": brc == 0,
        # P1 -- a break as its own run no longer makes the paragraph unusable
        "breaks: P1 applied, not RUNS NOT ADJACENT": "40 hours" in visible(bp1),
        # char-level refinement marks the digit that changed, not the whole token, as everywhere else
        "breaks: P1 marked only the changed digit":
            ">3</w:delText>" in bp1 and ">4</w:t></w:r></w:ins>" in bp1,
        "breaks: P1 left the heading and the rest of the sentence unmarked":
            not any(w in deleted(bp1) for w in ("Leave", "hours worked", "accrue")),
        "breaks: P1 kept its line break": bp1.count("<w:br/>") == 1,
        "breaks: P1 kept the bold heading run": "<w:b/>" in bp1,

        # P2 -- THE SILENT MISS. Text after an in-run break must be part of the paragraph the builder
        # diffs against. If it is not, the second sentence comes back as an INSERTION beside the
        # original it duplicates, and the run reports success.
        "breaks: P2 second sentence NOT duplicated":
            visible(bp2).count("Coverage is subject to the plan documents") == 1,
        "breaks: P2 second sentence NOT marked as an insertion":
            "Coverage" not in "".join(re.findall(r"<w:ins\b.*?</w:ins>", bp2, re.S)),
        "breaks: P2 the real change WAS made": "60th" in visible(bp2),
        "breaks: P2 marked only the changed digit":
            ">3</w:delText>" in bp2 and ">6</w:t></w:r></w:ins>" in bp2,
        "breaks: P2 left the second sentence unmarked": "Coverage" not in deleted(bp2),
        "breaks: P2 kept its line break": bp2.count("<w:br/>") == 1,

        # P3 -- a hyperlink elsewhere in the paragraph no longer blocks the edit, and survives it
        "breaks: P3 the stale figure was struck": ">$1,100" in bp3,
        "breaks: P3 the hyperlink survives": '<w:hyperlink r:id="rId7">' in bp3,
        "breaks: P3 the link text is untouched": "advoslegal.com</w:t>" in bp3
            and "advoslegal.com</w:delText>" not in bp3,
        "breaks: P3 the relationship part is byte-identical": bsrc_rels == bout_rels,

        # and nothing in this fixture may be reported as applied when it was not
        "breaks: nothing reported UNMATCHED": "UNMATCHED" not in blog.upper(),
    })

    # ---------- fixture 4b: a whole-paragraph `new` on a paragraph we can only partly reach ----------
    # The anti-silent-partial rule. P3's text is split by its hyperlink, so a `new` meant for the WHOLE
    # paragraph can only ever be applied to one side of it. That must be refused by name, never applied
    # to the reachable half, which is the shape of the bug this fixture exists for.
    b2ch = os.path.join(tmp, "breaks_changes2.json"); b2out = os.path.join(tmp, "breaks_out2.docx")
    json.dump({"source": bfx, "author": "ADVOS",
               "changes": [{"para": "The current fee is",
                            "new": "The current fee is posted at advoslegal.com for reference."}]},
              open(b2ch, "w"))
    b2rc, b2log = run_builder([b2ch, bfx, b2out, os.path.join(tmp, "b2.html")])
    b2doc = zipfile.ZipFile(b2out).read("word/document.xml").decode() if os.path.exists(b2out) else ""
    b2p3 = para_with(b2doc, "is posted at")
    checks.update({
        "breaks: split-paragraph `new` is REFUSED": "UNMATCHED" in b2log.upper(),
        "breaks: ...and the refusal names the splitter": "w:hyperlink" in b2log,
        "breaks: ...and the paragraph is left untouched, not half-applied":
            "<w:del " not in b2p3 and "<w:ins " not in b2p3,
    })

    # ---------- fixture 4: a source whose comments part is EMPTY and SELF-CLOSED ----------
    #
    # This is the shape our OWN generated documents ship (docx-js writes <w:comments .../> with no
    # closing tag when there are no comments). A file a counterparty sent from Word carries a
    # populated comments part with a real </w:comments>, which is why this never showed up in CAM
    # work: it only bites documents we generated ourselves.
    #
    # WHAT IT CAUGHT. _merge_comments tested `"<w:comments" in existing` and then did
    # replace("</w:comments>", ...). For a self-closed root the test passes and the replace matches
    # nothing, so the comment was dropped while _inject_version_bubble had already written
    # <w:commentReference w:id="1"/> into document.xml. A reference to a comment that does not
    # exist is what Word reports as "Word found unreadable content", and recovering opens the text
    # as an unsaved Document 1, so edits made there never save back to the file.
    #
    # WHY THE SUITE COULD NOT SEE IT. The package stays well-formed XML, so validation passes; the
    # builder reports applied:N with no unmatched and no error. Six client redlines went out that
    # way on 2026-11-23 and the suite was 72/72 green the whole time. The assertion that matters is
    # not "is there a comment" but "does every reference have a comment", because that is the
    # invariant Word actually enforces.
    fx4 = os.path.join(tmp, "selfclosed.docx")
    out4 = os.path.join(tmp, "out4.docx"); html4 = os.path.join(tmp, "out4.html")
    ch4 = os.path.join(tmp, "changes4.json")
    CT4 = CT_MIN.replace("</Types>",
        '<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/></Types>')
    DOC4 = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s"><w:body>'
            '<w:p><w:r><w:t xml:space="preserve">The Provider shall deliver the Services with reasonable care.</w:t></w:r></w:p>'
            '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/></w:sectPr></w:body></w:document>') % W
    # The whole point of the fixture: self-closed, no </w:comments>.
    COMMENTS4 = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:comments xmlns:w="%s"/>' % W
    DRELS4 = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
              '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments" Target="comments.xml"/></Relationships>')
    with zipfile.ZipFile(fx4, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT4); z.writestr("_rels/.rels", RELS)
        z.writestr("word/_rels/document.xml.rels", DRELS4)
        z.writestr("word/document.xml", DOC4); z.writestr("word/comments.xml", COMMENTS4)
    json.dump({"source": fx4, "author": "ADVOS",
               "changes": [{"para": "The Provider shall deliver",
                            "new": "The Provider shall deliver the Services with reasonable skill and care."}]},
              open(ch4, "w"))
    rc4, log4 = run_builder([ch4, fx4, out4, html4, "--version-label", "ADVOS 2026-11-23 redline"])
    z4 = zipfile.ZipFile(out4, "r")
    doc4 = z4.read("word/document.xml").decode("utf-8")
    cx4 = z4.read("word/comments.xml").decode("utf-8") if "word/comments.xml" in z4.namelist() else ""
    ref_ids = set(re.findall(r'<w:commentReference w:id="(\d+)"', doc4))
    com_ids = set(re.findall(r'<w:comment w:id="(\d+)"', cx4))
    checks.update({
        "self-closed comments: the build succeeds": rc4 == 0,
        "self-closed comments: the version bubble IS written to comments.xml": bool(com_ids),
        "self-closed comments: NO reference points at a missing comment (what Word rejects)":
            ref_ids.issubset(com_ids),
        # This change is a pure INSERTION ("skill and "), so there is an ins and correctly no del.
        # The first version of this line asserted both and failed against a working builder, which
        # is the test being wrong rather than the code.
        "self-closed comments: the redline itself still applied":
            "<w:ins " in doc4 and "skill and" in re.sub(r"<[^>]+>", "", doc4),
        "self-closed comments: the part is no longer self-closed": "</w:comments>" in cx4,
    })

    # ---------------------------------------------------------------------------------------
    # A SOURCE THAT ALREADY HAS COMMENTS. Reported 2026-12-08, Riverside LOI, 11 comments.
    # Two builds of the same document, because the two failures were on opposite paths: the
    # label path collided on an id, the no-label path dropped the part entirely.
    # ---------------------------------------------------------------------------------------
    src5 = os.path.join(tmp, "commented.docx")
    make_commented_fixture(src5, n_comments=11)
    spec5 = os.path.join(tmp, "spec5.json")
    json.dump({"source": src5, "author": "ADVOS",
               "changes": [{"para": "The Company shall pay the Fee within thirty days.",
                            "new": "The Company shall pay the Fee within forty-five days."}]},
              open(spec5, "w"))

    # --- no --version-label: the quiet path, the one that threw the comments away -------------
    out5a = os.path.join(tmp, "out5a.docx")
    rc5a, log5a = run_builder([spec5, src5, out5a, os.path.join(tmp, "out5a.html")])
    names5a = names_of(out5a)
    has_part_a = "word/comments.xml" in names5a
    cx5a = part_of(out5a, "word/comments.xml")
    doc5a = part_of(out5a)

    # --- with --version-label: the path that collided on w:id="1" -----------------------------
    out5b = os.path.join(tmp, "out5b.docx")
    rc5b, log5b = run_builder([spec5, src5, out5b, os.path.join(tmp, "out5b.html"),
                               "--version-label", "VIN 1.01.01"])
    cx5b = part_of(out5b, "word/comments.xml")
    doc5b = part_of(out5b)
    ids5b = comment_ids_in(cx5b)

    checks.update({
        # Without a label. The whole failure is that the part disappears, so this is the check
        # that would have caught it, and it is deliberately the first one.
        "source comments: the part survives a build that adds none": has_part_a,
        "source comments: all 11 are still there": comment_ids_in(cx5a) == list(range(11)),
        "source comments: no reference is left dangling":
            has_part_a and referenced_ids_in(doc5a) <= set(comment_ids_in(cx5a)),
        "source comments: the redline itself still applied":
            "<w:ins " in doc5a and "forty-five" in re.sub(r"<[^>]+>", "", doc5a),

        # With a label. The collision was two comments numbered 1, which a duplicate check sees
        # and a membership check does not: ids5b must have no repeats at all.
        "version label: no duplicate comment id": len(ids5b) == len(set(ids5b)),
        "version label: the client's 11 comments are untouched": set(range(11)) <= set(ids5b),
        "version label: the label took the next free id, not a used one": 11 in ids5b,
        "version label: exactly one range start per id":
            all(doc5b.count('<w:commentRangeStart w:id="%d"/>' % i) == 1 for i in set(ids5b)),
        "version label: every reference points at a real comment":
            referenced_ids_in(doc5b) <= set(ids5b),
    })

    # ---------------------------------------------------------------------------------------
    # NO ZIP DIRECTORY ENTRIES. validate.py flags them as breaking cloud co-edit, so every
    # redline needed a manual `zip -dq '*/'` before it could go out.
    # ---------------------------------------------------------------------------------------
    src6 = os.path.join(tmp, "withdirs.docx")
    with zipfile.ZipFile(src6, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/", b"")          # an explicit directory entry, as some zippers write
        z.writestr("_rels/", b"")
        z.writestr("[Content_Types].xml", CT_MIN); z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml",
                   ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s"><w:body>'
                    '<w:p><w:r><w:t xml:space="preserve">The Fee is due on demand.</w:t></w:r></w:p>'
                    '</w:body></w:document>') % W)
    spec6 = os.path.join(tmp, "spec6.json")
    json.dump({"source": src6, "author": "ADVOS",
               "changes": [{"para": "The Fee is due on demand.",
                            "new": "The Fee is due within ten days."}]}, open(spec6, "w"))
    out6 = os.path.join(tmp, "out6.docx")
    run_builder([spec6, src6, out6, os.path.join(tmp, "out6.html")])
    names6 = names_of(out6)

    checks.update({
        "zip: the source's directory entries are gone":
            not [n for n in names6 if n.endswith("/")],
        "zip: the real parts all survived":
            "word/document.xml" in names6 and "[Content_Types].xml" in names6 and "_rels/.rels" in names6,
    })

    # ---------------------------------------------------------------------------------------
    # THE TWO ORDERING TRAPS. Reported 2026-11-23. Both produce a redline that ACCEPTS to the
    # correct text while READING wrong, which is why neither shows up in a before/after check.
    # ---------------------------------------------------------------------------------------
    src7 = os.path.join(tmp, "order.docx")
    with zipfile.ZipFile(src7, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT_MIN); z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml",
                   ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s"><w:body>'
                    '<w:p><w:r><w:t xml:space="preserve">Section 7.5 Officers and Managers.</w:t></w:r></w:p>'
                    '<w:p><w:r><w:t xml:space="preserve">Section 8 Indemnity.</w:t></w:r></w:p>'
                    '</w:body></w:document>') % W)

    # --- trap (b): three inserts on one anchor must come out in the order written -------------
    spec7 = os.path.join(tmp, "spec7.json")
    json.dump({"source": src7, "author": "ADVOS", "changes": [
        {"insert_after": "Section 7.5 Officers and Managers.", "new": "FIRST inserted paragraph."},
        {"insert_after": "Section 7.5 Officers and Managers.", "new": "SECOND inserted paragraph."},
        {"insert_after": "Section 7.5 Officers and Managers.", "new": "THIRD inserted paragraph."}]},
        open(spec7, "w"))
    out7 = os.path.join(tmp, "out7.docx")
    rc7, log7 = run_builder([spec7, src7, out7, os.path.join(tmp, "out7.html")])
    doc7 = part_of(out7)
    flat7 = re.sub(r"<[^>]+>", "", doc7)
    pos7 = [flat7.find(x) for x in ("FIRST inserted", "SECOND inserted", "THIRD inserted")]

    # --- trap (a): an insert anchored on a paragraph a later change rewrites ------------------
    spec8 = os.path.join(tmp, "spec8.json")
    # NOTE THE TWO LOCATES. "Section 7.5" and "and Managers." are different substrings of the
    # SAME paragraph, and neither contains the other. A detector built on string containment
    # would not see this collision at all; the span-based one resolves both against the original
    # document and finds they hit the same <w:p>. That is the point of the test.
    json.dump({"source": src7, "author": "ADVOS", "changes": [
        {"insert_after": "Section 7.5", "new": "A new subsection."},
        {"para": "and Managers.", "new": "Section 7.5 Officers, Managers and Agents."}]},
        open(spec8, "w"))
    out8 = os.path.join(tmp, "out8.docx")
    rc8, log8 = run_builder([spec8, src7, out8, os.path.join(tmp, "out8.html")])
    doc8 = part_of(out8)
    flat8 = re.sub(r"<[^>]+>", "", doc8)

    checks.update({
        "insert order: all three landed": all(x >= 0 for x in pos7),
        "insert order: they are in the order the spec wrote them, not reversed":
            all(x >= 0 for x in pos7) and pos7 == sorted(pos7),

        "ordering collision: it is refused, not silently applied":
            "ORDERING COLLISION" in log8,
        "ordering collision: the refusal names the later change that caused it":
            "and Managers." in log8,
        "ordering collision: it is caught though neither locate contains the other":
            "ORDERING COLLISION" in log8
            and "Section 7.5" not in "and Managers." and "and Managers." not in "Section 7.5",
        "ordering collision: NEITHER change was applied":
            "A new subsection." not in flat8 and "Managers and Agents" not in flat8,
        "ordering collision: the rest of the document is untouched":
            "Section 8 Indemnity." in flat8,
    })

    # ---------------------------------------------------------------------------------------
    # AN INSERTED PARAGRAPH CAN NOW HOLD MORE THAN ONE RUN. The real-world case is a new section
    # with a BOLD heading and a ROMAN body, which a single-run insert cannot render at all.
    # The anchor here is bold, so the old behaviour made the whole insertion bold.
    # ---------------------------------------------------------------------------------------
    src9 = os.path.join(tmp, "runs.docx")
    with zipfile.ZipFile(src9, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT_MIN); z.writestr("_rels/.rels", RELS)
        z.writestr("word/document.xml",
                   ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s"><w:body>'
                    '<w:p><w:r><w:rPr><w:rStyle w:val="Strong"/><w:b/><w:sz w:val="24"/></w:rPr>'
                    '<w:t xml:space="preserve">Section 7.5 Officers.</w:t></w:r></w:p>'
                    '</w:body></w:document>') % W)
    spec9 = os.path.join(tmp, "spec9.json")
    json.dump({"source": src9, "author": "ADVOS", "changes": [
        {"insert_after": "Section 7.5 Officers.",
         "new": [{"text": "Section 7.6 Indemnity.", "bold": True},
                 {"text": "  Each party shall indemnify the other.", "bold": False}]}]},
        open(spec9, "w"))
    out9 = os.path.join(tmp, "out9.docx")
    rc9, log9 = run_builder([spec9, src9, out9, os.path.join(tmp, "out9.html")])
    doc9 = part_of(out9)
    ins9 = re.findall(r"<w:ins\b.*?</w:ins>", doc9, re.S)
    heading_run = [r for r in ins9 if "Section 7.6 Indemnity." in r]
    body_run = [r for r in ins9 if "shall indemnify the other." in r]

    # A STRING STILL BEHAVES EXACTLY AS IT DID. This is the check that stops the new path from
    # quietly changing every existing spec in the firm.
    spec10 = os.path.join(tmp, "spec10.json")
    json.dump({"source": src9, "author": "ADVOS", "changes": [
        {"insert_after": "Section 7.5 Officers.", "new": "Section 7.6 Indemnity applies."}]},
        open(spec10, "w"))
    out10 = os.path.join(tmp, "out10.docx")
    run_builder([spec10, src9, out10, os.path.join(tmp, "out10.html")])
    doc10 = part_of(out10)
    ins10 = [r for r in re.findall(r"<w:ins\b.*?</w:ins>", doc10, re.S) if "Indemnity applies." in r]

    checks.update({
        "insert runs: both pieces landed": bool(heading_run) and bool(body_run),
        "insert runs: the heading is bold": bool(heading_run) and "<w:b/>" in heading_run[0],
        "insert runs: the body is NOT bold": bool(body_run) and "<w:b/>" not in body_run[0],
        "insert runs: the anchor's other formatting is inherited by both":
            bool(heading_run) and bool(body_run)
            and 'w:val="Strong"' in heading_run[0] and 'w:val="Strong"' in body_run[0]
            and '<w:sz w:val="24"/>' in body_run[0],
        "insert runs: a plain string still inherits the anchor exactly":
            bool(ins10) and "<w:b/>" in ins10[0] and 'w:val="Strong"' in ins10[0],
    })

    # ---------------------------------------------------------------------------------------
    # AN XML ENTITY IN A CHANGE gets a warning, not a refusal. A document can legitimately quote
    # one, so both directions are tested: the warning fires, and the build still completes.
    # ---------------------------------------------------------------------------------------
    spec11 = os.path.join(tmp, "spec11.json")
    json.dump({"source": src7, "author": "ADVOS", "changes": [
        {"para": "Section 8 Indemnity.", "new": "Section 8 &quot;Indemnity&quot; applies."}]},
        open(spec11, "w"))
    out11 = os.path.join(tmp, "out11.docx")
    rc11, log11 = run_builder([spec11, src7, out11, os.path.join(tmp, "out11.html")])
    doc11 = part_of(out11)

    spec12 = os.path.join(tmp, "spec12.json")
    json.dump({"source": src7, "author": "ADVOS", "changes": [
        {"para": "Section 8 Indemnity.", "new": "Section 8 Indemnity and contribution."}]},
        open(spec12, "w"))
    out12 = os.path.join(tmp, "out12.docx")
    rc12, log12 = run_builder([spec12, src7, out12, os.path.join(tmp, "out12.html")])

    checks.update({
        "xml entity: the spec gets a warning": "XML entity" in log11,
        "xml entity: it is a warning, so the build still completes":
            rc11 == 0 and "Indemnity" in re.sub(r"<[^>]+>", "", doc11),
        "xml entity: a clean spec gets NO such warning": "XML entity" not in log12,
    })

    ok = all(checks.values()); npass = sum(1 for v in checks.values() if v)
    for k, v in checks.items():
        print(("PASS " if v else "FAIL ") + k)
    print("\n%s: %d/%d" % ("ALL PASS" if ok else "FAILURES", npass, len(checks)))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
