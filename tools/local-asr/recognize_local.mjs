import { env, pipeline } from '@huggingface/transformers';
import { fileURLToPath } from 'node:url';

// The model was downloaded during setup. Only open files from the laptop.
env.allowRemoteModels = false;
env.allowLocalModels = true;
env.localModelPath = fileURLToPath(new URL('../../models/', import.meta.url));
const chunks = [];
for await (const chunk of process.stdin) chunks.push(chunk);
const bytes = Buffer.concat(chunks);
const audio = new Float32Array(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length));
const model = process.env.VOXLOCAL_MODEL === 'medium' ? 'whisper-medium.en' : 'whisper-small.en';
const recognize = await pipeline('automatic-speech-recognition', model, {
  device: 'cpu', dtype: 'q8', local_files_only: true,
});
try {
  const { text } = await recognize(audio, { do_sample: false, num_beams: 3, chunk_length_s: 30, stride_length_s: 5 });
  console.log(text.trim() || '(No speech recognized.)');
} finally {
  await recognize.dispose();
}


