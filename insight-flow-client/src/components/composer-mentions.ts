/** Insert @filename tokens into the prompt input at the caret. */

export function mentionToken(filename: string) {
  return filename.includes(" ") ? `@"${filename}"` : `@${filename}`
}

export function insertMention(
  value: string,
  mention: string,
  caret: number | null
) {
  const at = caret ?? value.length
  const before = value.slice(0, at)
  const after = value.slice(at)
  const needsLeadingSpace = before.length > 0 && !/\s$/.test(before)
  const needsTrailingSpace = after.length > 0 && !/^\s/.test(after)
  const token = `${needsLeadingSpace ? " " : ""}${mention}${needsTrailingSpace ? " " : ""}`
  return {
    nextValue: `${before}${token}${after}`,
    nextCaret: before.length + token.length,
  }
}
