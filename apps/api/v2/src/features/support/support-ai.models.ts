export const supportAiModels = {
  '@cf/google/gemma-4-26b-a4b-it': {
    name: 'Google Gemma 4 26B A4B',
    input_neurons_per_million: 9091,
    output_neurons_per_million: 27273,
  },
  '@cf/openai/gpt-oss-20b': {
    name: 'OpenAI gpt-oss-20b',
    input_neurons_per_million: 18182,
    output_neurons_per_million: 27273,
  },
} as const;

export type SupportAiModel = keyof typeof supportAiModels;
