/**
 * Rehype plugin for streaming replies: wraps each word in a span so newly
 * appended words fade in (see `.assistant-word-fade` in globals.css).
 * Code blocks stay verbatim since they read by line, not by word.
 */

type HastText = { type: "text"; value: string }
type HastElement = {
  type: "element"
  tagName: string
  properties: Record<string, unknown>
  children: HastNode[]
}
type HastNode = HastText | HastElement | { type: string; children?: HastNode[] }
type HastParent = { children: HastNode[] }

const WORD_FADE_CLASS = "assistant-word-fade"
const VERBATIM_TAGS = new Set(["code", "pre"])

function wordSpansFor(text: string): HastNode[] {
  return text
    .split(/(\s+)/)
    .filter((token) => token.length > 0)
    .map((token): HastNode =>
      /^\s+$/.test(token)
        ? { type: "text", value: token }
        : {
            type: "element",
            tagName: "span",
            properties: { className: [WORD_FADE_CLASS] },
            children: [{ type: "text", value: token }],
          }
    )
}

function wrapWordsIn(parent: HastParent): void {
  parent.children = parent.children.flatMap((child): HastNode[] => {
    if (child.type === "text") {
      return wordSpansFor((child as HastText).value)
    }
    const element = child as HastElement
    if (element.type === "element" && !VERBATIM_TAGS.has(element.tagName)) {
      wrapWordsIn(element)
    }
    return [child]
  })
}

export function rehypeWordFade() {
  return (tree: HastParent) => {
    wrapWordsIn(tree)
  }
}
