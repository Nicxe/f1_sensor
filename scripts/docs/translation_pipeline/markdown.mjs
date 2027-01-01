// Keep offsets and slicing in the same UTF-16 coordinate system as remark.
// Never stringify the tree: bytes outside editable ranges belong to the author.
import {createHash} from 'node:crypto';
import {json} from 'node:stream/consumers';
import Slugger from 'github-slugger';
import {toString} from 'mdast-util-to-string';
import {unified} from 'unified';
import parse from 'remark-parse';
import mdx from 'remark-mdx';
import frontmatter from 'remark-frontmatter';
import gfm from 'remark-gfm';
import directive from 'remark-directive';
import {isMap, isScalar, LineCounter, parseDocument} from 'yaml';

const parser = unified().use(parse).use(mdx).use(frontmatter).use(gfm).use(directive);
const fields = new Set(['title', 'sidebar_label', 'description', 'label']);
const digest = value => createHash('sha256').update(value).digest('hex');
const marker = /⟦P(\d+)⟧/g;
const protectedTags = new Set(['CodeBlock', 'kbd', 'code', 'pre', 'samp', 'script', 'style']);
const technical = /\b(?:binary_sensor|button|calendar|image|number|select|sensor|switch)\.(?:[a-z0-9_]|\\_)+\b|\b(?:custom|mdi):[\w-]+|\b[a-z]\w*_[a-z0-9_]+\b/gi;
const literal = new RegExp([
  technical.source,
  /(\x60+)[^\r\n]*?\1/.source,
  /https?:\/\/[^\s\]]+/.source,
  /\\[!-/:-@[-\x60{-~]|&(?:#\d+|#x[\da-f]+|\w+);|\{[a-z_][\w.-]*\}/.source,
].join('|'), 'gi');

function metadata(node, text, emit) {
  const offset = node.position.start.offset + text.slice(node.position.start.offset).indexOf('\n') + 1;
  const raw = text.slice(offset, node.position.end.offset).replace(/---[ \t]*$/, '');
  const lines = new LineCounter();
  const doc = parseDocument(raw, {lineCounter: lines});
  if (doc.errors.length) throw doc.errors[0];
  if (!isMap(doc.contents)) return;
  for (const {key, value} of doc.contents.items) {
    if (!fields.has(key.value) || !isScalar(value) || typeof value.value !== 'string') continue;
    const [start, end] = value.range;
    const kind = 'frontmatter.' + key.value;
    const line = lines.linePos(start).line + 1;
    // Preserve block headers, indentation, folding and chomping indicators.
    if (value.type.startsWith('BLOCK_')) {
      const rows = raw.slice(start, end).matchAll(/[^\r\n]+/g);
      rows.next();
      for (const row of rows) {
        const pos = start + row.index;
        const left = pos + row[0].length - row[0].trimStart().length;
        if (row[0].trim()) emit(offset + left, offset + pos + row[0].trimEnd().length,
          lines.linePos(pos).line + 1, kind);
      }
    } else {
      emit(offset + start, offset + end, line, kind, value.value);
    }
  }
}

function inspect(text, path) {
  const tree = parser.parse(text);
  const fingerprint = digest(text);
  const ranges = [];
  const structure = [];
  const headings = [];
  const slugs = new Slugger();
  const raw = n => text.slice(n.position.start.offset, n.position.end.offset);

  function emit(start, end, line, kind, scalar, gaps = [], anchor) {
    const original = text.slice(start, end);
    const value = scalar ?? original;
    if (/⟦P\d+⟧/.test(value)) throw new Error('Reserved marker at line ' + line);
    const protectedText = [];
    function protect(part) {
      return '⟦P' + (protectedText.push(part) - 1) + '⟧';
    }
    let source = '';
    let cursor = 0;
    for (const [left, right] of gaps) {
      source += value.slice(cursor, left - start).replace(literal, protect);
      const gap = text.slice(left, right);
      source += gap.replace(/\S.*\S|\S/, protect);
      cursor = right - start;
    }
    source += value.slice(cursor).replace(literal, protect);
    if (!/\p{L}/u.test(source.replace(marker, ''))) return;
    if (anchor) protectedText.push('#' + anchor);
    const hash = digest(original);
    const item = {
      id: [path, kind, line, start, hash.slice(0, 12)].join(':'),
      source_path: path, line, kind, source, context: path + ' ' + kind,
      protected: protectedText, placeholders: protectedText.filter(s => s.startsWith('{')),
      source_sha256: hash, document_sha256: fingerprint,
      ...(anchor && {heading_anchor: anchor}),
    };
    ranges.push({start, end, item, scalar});
  }

  // Group visible text on one line within one paragraph, heading or table cell.
  // Inline syntax between text nodes becomes opaque, ordered placeholders.
  function prose(block) {
    let anchor;
    if (block.type === 'heading') {
      const last = block.children.at(-1);
      if (last?.type === 'mdxTextExpression') {
        const program = last.data?.estree;
        if (program?.body.length === 0 && program.comments?.length === 1) {
          anchor = program.comments[0].value.trim().match(/^#(\S+)/)?.[1];
        }
      }
      // Docusaurus gives explicit comment IDs priority over generated slugs.
      headings.push({id: anchor ?? slugs.slug(toString(block)), explicit: !!anchor,
        end: last?.position.end.offset ?? block.position.end.offset});
    }
    let kind = block.type;
    if (block.type === 'heading') kind = 'heading.' + block.depth;
    if (block.data?.directiveLabel) kind = 'admonition';
    if (block.children.length === 1 && (block.children[0].type === 'link' || block.children[0].name === 'Link')) kind = 'link_label';
    let group;
    function flush() {
      if (group) emit(group.start, group.end, group.line, kind, undefined, group.gaps, anchor);
      group = undefined;
    }
    function visit(node) {
      if (protectedTags.has(node.name)) return;
      const {start} = node.position;
      if (node.type === 'image' || node.type === 'imageReference') {
        flush();
        if (node.type === 'imageReference' && node.referenceType !== 'full') return;
        const alt = raw(node).match(/^!\[((?:\\.|[^\]\\])*)\]/)?.[1];
        if (alt && !/[\r\n[]/.test(alt)) emit(start.offset + 2, start.offset + 2 + alt.length, start.line, 'image_alt');
        return;
      }
      // Shortcut/collapsed references and autolinks use their label as destination.
      if (node.type === 'linkReference' && node.referenceType !== 'full') return;
      if (node.type === 'link' && (!raw(node).startsWith('[') || /^https?:\/\//i.test(toString(node)))) return;
      if (node.type === 'text') {
        let line = start.line;
        let pos = start.offset;
        for (const row of raw(node).split(/(?<=\n)/)) {
          // A multiline text node may include quote prefixes absent from its value.
          const prefix = line === start.line ? /^\s*/ : /^(?:[ \t]*>[ \t]?)*\s*/;
          const left = pos + row.match(prefix)[0].length;
          let right = pos + row.trimEnd().length;
          // remark-directive treats the suffix of custom:button-card as a
          // separate directive. Leave its namespace attached to that suffix.
          if (text[right] === ':') right -= row.match(/\b(?:custom|mdi)$/i)?.[0].length ?? 0;
          if (left < right) {
            if (group && group.line !== line) flush();
            if (!group) group = {start: left, line, end: left, gaps: []};
            if (group.end < left) group.gaps.push([group.end, left]);
            group.end = right;
          }
          line++;
          pos += row.length;
        }
      } else {
        node.children?.forEach(visit);
      }
    }
    block.children.forEach(visit);
    flush();
  }

  // Keep the JSX structure and all executable expressions opaque. Only
  // literal display text on the site's two documentation components is editable.
  function attribute(node, attr) {
    if (node.type !== 'mdxJsxFlowElement' || attr.type !== 'mdxJsxAttribute') return raw(attr);
    const {name, position, value} = attr;
    if (typeof value === 'string' && (
      (node.name === 'Figure' && ['alt', 'caption'].includes(name)) ||
      (node.name === 'FlowSteps' && name === 'label')
    )) {
      const quote = raw(attr).search(/['"]/);
      if (quote < 0) return raw(attr);
      emit(position.start.offset + quote, position.end.offset, position.start.line,
        'jsx.' + node.name + '.' + name, value);
      return raw(attr).slice(0, quote) + '""';
    }
    if (node.name !== 'FlowSteps' || name !== 'steps') return raw(attr);
    const steps = value?.data?.estree?.body?.[0]?.expression;
    if (steps?.type !== 'ArrayExpression') return raw(attr);
    let cursor = position.start.offset;
    let structure = '';
    for (const step of steps.elements) {
      if (step?.type !== 'ObjectExpression') continue;
      for (const field of step.properties) {
        if (field.type !== 'Property' || field.computed || field.key.type !== 'Identifier' ||
            !['title', 'description'].includes(field.key.name)) continue;
        const entry = field.value;
        if (entry.type !== 'Literal' || typeof entry.value !== 'string') continue;
        emit(entry.start, entry.end, entry.loc.start.line, 'step.' + field.key.name, entry.value);
        structure += text.slice(cursor, entry.start) + '""';
        cursor = entry.end;
      }
    }
    return structure + text.slice(cursor, position.end.offset);
  }

  function walk(node, inBlock = false) {
    const {type, name, depth, url, title, identifier, ordered, start, checked, align} = node;
    if (protectedTags.has(name)) {
      structure.push([type, raw(node)]);
      return;
    }
    const attributes = Array.isArray(node.attributes) ? node.attributes.map(attr => attribute(node, attr)) : node.attributes;
    structure.push([type, name, attributes, depth, url, title, identifier, ordered, start, checked, align,
      node.children?.length, node.data?.directiveLabel,
      !node.children && !['text', 'yaml', 'image', 'imageReference'].includes(type) ? raw(node) : null]);
    if (type === 'yaml') metadata(node, text, emit);
    const block = ['paragraph', 'tableCell', 'heading'].includes(type);
    if (block && !inBlock) prose(node);
    node.children?.forEach(child => walk(child, inBlock || block));
  }
  walk(tree);
  return {ranges, headings, structure: JSON.stringify(structure)};
}

function processFile({text, path, translations}) {
  // micromark drops a leading BOM before calculating positions.
  const bom = text.startsWith('\uFEFF') ? '\uFEFF' : '';
  text = text.slice(bom.length);
  const {ranges, headings, structure} = inspect(text, path);
  if (!translations) return ranges.map(range => range.item);
  const targets = new Map(translations.map(row => [row.id, row]));
  if (targets.size !== ranges.length || targets.size !== translations.length) {
    throw new Error('Incomplete or duplicate translation units');
  }
  let output = '';
  let cursor = 0;
  for (const {item, start, end, scalar} of ranges) {
    const row = targets.get(item.id);
    if (!row || row.document_sha256 !== item.document_sha256 || row.source !== item.source) {
      throw new Error('Source changed or stale translation at ' + item.id);
    }
    const target = row.target;
    if (target === item.source) continue;
    if (typeof target !== 'string' || !target.replace(marker, '').trim() || (scalar === undefined && /[\r\n]/.test(target)) ||
        JSON.stringify(target.match(marker)) !== JSON.stringify(item.source.match(marker))) {
      throw new Error('Invalid text or protected markers at ' + item.id);
    }
    const value = target.replace(marker, (_, index) => item.protected[Number(index)]);
    const original = scalar ?? text.slice(start, end);
    if (JSON.stringify(original.match(technical)) !== JSON.stringify(value.match(technical))) {
      throw new Error('Technical identifier changed at ' + item.id);
    }
    // Quoted JSX attributes use character references. Step values are JS strings.
    const encoded = item.kind.startsWith('jsx.')
      ? '"' + value.replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;') + '"'
      : scalar === undefined ? value : JSON.stringify(value);
    output += text.slice(cursor, start) + encoded;
    cursor = end;
  }
  output += text.slice(cursor);
  if (output === text) return bom + text;
  const translated = inspect(output, path);
  if (translated.structure !== structure) {
    throw new Error('Translation changed Markdown or MDX structure');
  }
  // Pin all generated IDs together: pinning only the first of two identical
  // headings would change the suffix Docusaurus generates for the second.
  if (headings.some((h, i) => h.id !== translated.headings[i].id)) {
    for (let i = headings.length - 1; i >= 0; i--) {
      const {id, explicit} = headings[i];
      if (!id || explicit) continue;
      const {end} = translated.headings[i];
      output = output.slice(0, end) + ' {/* #' + id + ' */}' + output.slice(end);
    }
    const pinned = inspect(output, path).headings;
    if (pinned.length !== headings.length || headings.some((h, i) => h.id !== pinned[i].id)) {
      throw new Error('Could not retain heading IDs');
    }
  }
  return bom + output;
}

const files = await json(process.stdin);
const results = [];
for (const file of files) {
  try {
    results.push(processFile(file));
  } catch (error) {
    console.error(file.path + ': ' + error.message);
    process.exit(1);
  }
}
process.stdout.write(JSON.stringify(results));
