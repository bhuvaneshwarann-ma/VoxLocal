import { env, pipeline } from '@huggingface/transformers';
import { fileURLToPath } from 'node:url';
import { createInterface } from 'node:readline';

env.allowRemoteModels = false;
env.allowLocalModels = true;
env.localModelPath = fileURLToPath(new URL('../../models/', import.meta.url));
const model = process.env.VOXLOCAL_MODEL === 'medium' ? 'whisper-medium.en' : 'whisper-small.en';
const lines = createInterface({ input: process.stdin, crlfDelay: Infinity });
let recognize;
try {
  for await (const line of lines) {
    try {
      const request = JSON.parse(line);
      recognize ??= await pipeline('automatic-speech-recognition', model, {
        device: 'cpu', dtype: 'q8', local_files_only: true,
      });
      const bytes = Buffer.from(request.audio, 'base64');
      const audio = new Float32Array(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length));
      const result = await recognize(audio, {
        do_sample: false, num_beams: 3, chunk_length_s: 30, stride_length_s: 5,
      });
      console.log(JSON.stringify({ text: result.text.trim() }));
    } catch (error) {
      console.log(JSON.stringify({ error: String(error) }));
    }
  }
} finally {
  if (recognize) await recognize.dispose();
}
