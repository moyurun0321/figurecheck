import type { Answer } from './help';

export type Mode = 'local' | 'luna' | 'terra';
export type Reply = Answer & {
  warning?: string;
  graph?: { url: string; title: string; rows: number; source: string; x: string; y: string; fit: string };
};

async function attachment(file: File) {
  const kind = file.name.split('.').pop()?.toLowerCase() ?? '';
  let blob: Blob = file;
  const image = ['image/jpeg', 'image/png', 'image/webp'].includes(file.type);
  if (image) {
    if (file.size > 10000000) throw new Error('Use an image under 10 MB.');
    const bitmap = await createImageBitmap(file);
    const scale = Math.min(1, 1600 / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    const context = canvas.getContext('2d')!;
    context.fillStyle = '#fff';
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    bitmap.close();
    blob = await new Promise<Blob>((resolve, reject) => canvas.toBlob(b => b ? resolve(b) :
      reject(new Error('Try a smaller image.')), 'image/jpeg', 0.8));
  } else if (!['csv', 'tsv', 'xlsx'].includes(kind)) throw new Error('Select a CSV, TSV, XLSX or chart image.');
  if (!blob.size || blob.size > 1048576) throw new Error('Choose a nonempty file under 1 MB after resizing.');
  const base64 = await new Promise<string>((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(',')[1]);
    reader.onerror = () => reject(new Error('Could not read this file.'));
    reader.readAsDataURL(blob);
  });
  return { kind: image ? 'jpeg' : kind, base64 };
}

export async function askAssistant(mode: Exclude<Mode, 'local'>, question: string, previous: string,
  local: Answer, file: File | null, table: string, signal: AbortSignal): Promise<Reply> {
  let upload;
  if (mode === 'terra' && file) {
    try { upload = await attachment(file); }
    catch (error) { return { answer: error instanceof Error ? error.message : 'Select a different file.' }; }
  }
  const response = await fetch('/help/ask', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, signal,
    body: JSON.stringify({ mode, question, previous, lesson: local.lesson, file: upload,
      table: mode === 'terra' && table ? table : undefined }),
  });
  if (response.status === 429) return { ...local, warning: 'AI limit reached. Showing built-in help.' };
  const data = await response.json();
  if (response.status === 400) return { answer: data.error || 'Check your message and remove any secret keys.' };
  if (!response.ok || typeof data.answer !== 'string') throw new Error();
  const graph = /^\/\?sid=[a-f0-9]{32}&/.test(data.graph?.url) ? data.graph : undefined;
  return { answer: data.answer, lesson: local.lesson, step: local.step, warning: data.warning, graph };
}
