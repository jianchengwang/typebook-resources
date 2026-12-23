export const tools=[
  {
    id: 'book', title: 'Storybook', status: 'local', pack: 'creative-studio', activity: 'book',
    detail: 'Read, practise and type one page at a time. Save to the bookshelf to edit or illustrate.',
    example: 'Tell a short story about a lost library card. Give me one clue on each page.'
  },
] as const
export const starters=[
  { shortcut: 'story', label: 'Create storybook', starter: 'Make a short illustrated storybook with separate pages about', path: 'M12 6Q6 2 2 5v14q5-3 10 0 5-3 10 0V5Q17 2 12 6v13' },
] as const
