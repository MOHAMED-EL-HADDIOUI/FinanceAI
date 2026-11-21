import React from 'react';

interface SafeHighlightProps {
  text?: string | null;
}

/**
 * Render search snippets containing `<mark>...</mark>` or `<em>...</em>`
 * tags using React text nodes instead of `dangerouslySetInnerHTML`.
 */
export const SafeHighlight: React.FC<SafeHighlightProps> = ({ text }) => {
  if (!text) return null;

  const segments = text.split(/(<mark>.*?<\/mark>|<em>.*?<\/em>)/gi);
  return (
    <>
      {segments.map((part, index) => {
        const markMatch = part.match(/^<(mark|em)>([\s\S]*)<\/\1>$/i);
        if (markMatch) {
          return (
            <mark key={index} className="bg-yellow-200 dark:bg-yellow-800/60 px-0.5 rounded">
              {markMatch[2]}
            </mark>
          );
        }
        return <React.Fragment key={index}>{part}</React.Fragment>;
      })}
    </>
  );
};
