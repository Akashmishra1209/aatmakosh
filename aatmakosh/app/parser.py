import re

class MarkdownParser:
    def __init__(self):
        self.wikilink_re = re.compile(r'\[\[(?:([A-Za-z0-9_-]+):)?([^\]|]+)(?:\|([^\]]+))?\]\]')
        self.footnote_ref_re = re.compile(r'\[\^([a-zA-Z0-9_-]+)\]')
        self.footnote_def_re = re.compile(r'^\[\^([a-zA-Z0-9_-]+)\]:\s*(.*)$')

    def slugify(self, text):
        """Convert a string to a URL-safe slug."""
        text = text.lower().strip()
        text = re.sub(r'[^\w\s-]', '', text)
        text = re.sub(r'[\s_-]+', '-', text)
        return text

    def parse(self, markdown_text):
        """
        Parses Markdown text into HTML, extracts WikiLinks, footnotes, and Table of Contents.
        Returns:
            html_content (str)
            toc (list of dicts: {'level': int, 'title': str, 'anchor': str})
            extracted_links (list of dicts: {'link_type': str, 'target_slug': str, 'label': str})
        """
        if not markdown_text:
            return "", [], []

        lines = markdown_text.splitlines()
        html_blocks = []
        toc = []
        extracted_links = []
        footnotes = {}
        
        # Temporary variables for block processing
        in_code_block = False
        code_lang = ""
        code_lines = []
        
        in_list = None  # 'ul' or 'ol'
        list_lines = []

        in_blockquote = False
        blockquote_lines = []

        paragraph_lines = []

        def flush_paragraph():
            nonlocal paragraph_lines
            if paragraph_lines:
                text = " ".join(paragraph_lines)
                html_blocks.append(f"<p>{self.parse_inline(text)}</p>")
                paragraph_lines = []

        def flush_list():
            nonlocal in_list, list_lines
            if in_list:
                html_blocks.append(f"<{in_list}>")
                for item in list_lines:
                    html_blocks.append(f"  <li>{self.parse_inline(item)}</li>")
                html_blocks.append(f"</{in_list}>")
                in_list = None
                list_lines = []

        def flush_blockquote():
            nonlocal in_blockquote, blockquote_lines
            if in_blockquote:
                # Recursively parse blockquote contents
                bq_text = "\n".join(blockquote_lines)
                # Just simple inline parsing here, or we can make it nested block elements
                html_blocks.append(f"<blockquote>{self.parse_inline(bq_text)}</blockquote>")
                in_blockquote = False
                blockquote_lines = []

        # First pass: Extract footnotes definitions and links
        clean_lines = []
        for line in lines:
            # Check for footnote definition
            match = self.footnote_def_re.match(line)
            if match:
                fn_id = match.group(1)
                fn_content = match.group(2)
                footnotes[fn_id] = fn_content
            else:
                clean_lines.append(line)
                # Also extract links from this line in the first pass
                for m in self.wikilink_re.finditer(line):
                    link_type = m.group(1) or 'WikiLink'
                    target_slug = m.group(2).strip().lower().replace(" ", "-")
                    label = m.group(3) or m.group(2)
                    extracted_links.append({
                        'link_type': link_type,
                        'target_slug': target_slug,
                        'label': label.strip()
                    })

        # Second pass: Parse block structures
        for line in clean_lines:
            # Fenced code blocks
            if line.strip().startswith("```"):
                if in_code_block:
                    # End code block
                    code_content = "\n".join(code_lines)
                    # Simple escape for code output
                    code_content = code_content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                    class_attr = f' class="language-{code_lang}"' if code_lang else ""
                    html_blocks.append(f"<pre><code{class_attr}>{code_content}</code></pre>")
                    in_code_block = False
                    code_lines = []
                else:
                    # Start code block
                    flush_paragraph()
                    flush_list()
                    flush_blockquote()
                    in_code_block = True
                    code_lang = line.strip()[3:].strip()
                continue

            if in_code_block:
                code_lines.append(line)
                continue

            # Blockquotes
            if line.startswith(">"):
                flush_paragraph()
                flush_list()
                in_blockquote = True
                blockquote_lines.append(line[1:].strip())
                continue
            elif in_blockquote:
                flush_blockquote()

            # Headings
            heading_match = re.match(r'^(#{1,6})\s+(.*)$', line)
            if heading_match:
                flush_paragraph()
                flush_list()
                level = len(heading_match.group(1))
                title = heading_match.group(2)
                anchor = self.slugify(title)
                
                # Only include ## and ### in the Table of Contents
                if level in (2, 3):
                    toc.append({
                        'level': level,
                        'title': title,
                        'anchor': anchor
                    })
                
                html_blocks.append(f"<h{level} id=\"{anchor}\">{self.parse_inline(title)}</h{level}>")
                continue

            # Lists
            ul_match = re.match(r'^[-*+]\s+(.*)$', line)
            ol_match = re.match(r'^\d+\.\s+(.*)$', line)
            
            if ul_match:
                flush_paragraph()
                if in_list != 'ul':
                    flush_list()
                in_list = 'ul'
                list_lines.append(ul_match.group(1))
                continue
            elif ol_match:
                flush_paragraph()
                if in_list != 'ol':
                    flush_list()
                in_list = 'ol'
                list_lines.append(ol_match.group(1))
                continue
            elif in_list and not line.strip():
                flush_list()
                continue

            # Paragraph or Empty line
            if not line.strip():
                flush_paragraph()
            else:
                if in_list:
                    flush_list()
                paragraph_lines.append(line)

        # Flush any remaining blocks
        flush_paragraph()
        flush_list()
        flush_blockquote()

        # Append Footnotes at the bottom if any exist
        if footnotes:
            html_blocks.append('<hr class="footnotes-sep">')
            html_blocks.append('<ol class="footnotes-list">')
            for fn_id, fn_content in footnotes.items():
                parsed_fn_content = self.parse_inline(fn_content)
                html_blocks.append(
                    f'  <li id="fn:{fn_id}" class="footnote-item">'
                    f'{parsed_fn_content} '
                    f'<a href="#fnref:{fn_id}" class="footnote-backref">↩</a>'
                    f'</li>'
                )
            html_blocks.append('</ol>')

        html_content = "\n".join(html_blocks)
        return html_content, toc, extracted_links

    def parse_inline(self, text):
        """Parses inline markdown like bold, italic, code, and WikiLinks."""
        if not text:
            return ""

        # Escape HTML tags (except those we generate)
        # Note: We do a very basic check. To keep things robust, we can escape common HTML entities:
        text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        # Restore escaped syntax for our wiki links and footnotes, since they contain < and >
        # We will parse inline elements carefully:
        
        # 1. Bold: **text**
        text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
        
        # 2. Italic: *text* or _text_
        text = re.sub(r'\*(.*?)\*', r'<em>\1</em>', text)
        text = re.sub(r'_(.*?)_', r'<em>\1</em>', text)

        # 3. Inline Code: `code`
        text = re.sub(r'`(.*?)`', r'<code>\1</code>', text)

        # 4. WikiLinks: [[link_type:slug|label]] or [[slug]]
        def replace_wikilink(match):
            link_type = match.group(1) or 'WikiLink'
            slug = match.group(2).strip().lower().replace(" ", "-")
            label = match.group(3) or match.group(2)
            
            # Format classes
            classes = f"wikilink wikilink-{link_type.lower()}"
            # Render a nice clean link
            return f'<a href="/entry/{slug}" class="{classes}" data-slug="{slug}" data-link-type="{link_type}">{label.strip()}</a>'

        text = self.wikilink_re.sub(replace_wikilink, text)

        # 5. Footnote references: [^1]
        text = self.footnote_ref_re.sub(
            r'<sup id="fnref:\1"><a href="#fn:\1" class="footnote-ref">\1</a></sup>', 
            text
        )

        return text
