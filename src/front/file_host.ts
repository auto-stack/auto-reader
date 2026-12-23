// Browser File ownership and transport only. Reader .at owns validation,
// upload tickets, import, duplicate handling and persistent book identities.
type LocalFile = { file: File; kind: string };
const selected = new Map<string, LocalFile>();
const active = new Map<string, { controller: AbortController; handle: string }>();
const cancelled = new Set<string>();

function failure(code: string, message: string, name = ''): string {
  return JSON.stringify({ ok: false, code, message, name });
}

async function envelope(response: Response): Promise<any> {
  let value: any = await response.json();
  for (let i = 0; i < 2 && typeof value === 'string'; i++) value = JSON.parse(value);
  return value;
}

async function post(path: string, body: unknown, signal?: AbortSignal): Promise<any> {
  const response = await fetch(path, { method: 'POST',
    headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal });
  const value = await envelope(response);
  if (!response.ok) throw new Error(value.message || value.error || `HTTP ${response.status}`);
  return value;
}

function choose(kind: 'book' | 'cover' | 'font'): Promise<string> {
  if (active.size === 0) { selected.clear(); cancelled.clear(); }
  return new Promise((resolve) => {
    const input = document.createElement('input');
    input.type = 'file';
    input.multiple = kind === 'book';
    input.accept = kind === 'book' ? '.txt,.md,.markdown,.epub,.pdf,.ad,.cbz,.cbr,.mobi,.azw,.azw3,.fb2,.fbz,.html,.htm,.mhtml,.mht,.zip'
      : kind === 'font' ? '.ttf,.otf' : '.png,.jpg,.jpeg,.webp';
    input.style.display = 'none';
    document.body.appendChild(input);
    let settled = false;
    const done = (value: string) => {
      if (settled) return;
      settled = true;
      input.remove();
      resolve(value);
    };
    input.onchange = () => {
      const files = Array.from(input.files || []);
      const rows = files.map((file) => {
        const local_id = crypto.randomUUID();
        selected.set(local_id, { file, kind });
        return { name: file.name, path: '', local_id };
      });
      done(JSON.stringify(rows));
    };
    input.oncancel = () => done('[]');
    try { input.click(); }
    catch (error) { done(JSON.stringify([{ code: 'picker_failed',
      message: String(error), name: '', path: '', local_id: '' }])); }
  });
}

export function pickLocalFiles(): Promise<string> { return choose('book'); }
export function pickCoverFile(): Promise<string> { return choose('cover'); }
// READER-010 T-03: local TTF/OTF managed font import (single file).
export function pickFontFile(): Promise<string> { return choose('font'); }

export async function transferLocalFile(local_id: string, kind: string): Promise<string> {
  const item = selected.get(local_id);
  if (!item) {
    if (cancelled.delete(local_id)) return failure('cancelled', '已取消文件传输');
    return failure('selection_lost', '文件选择已失效，请重新选择');
  }
  if (item.kind !== kind) return failure('selection_lost', '文件选择已失效，请重新选择');
  const controller = new AbortController();
  const transfer = { controller, handle: '' };
  active.set(local_id, transfer);
  try {
    const ticket = await post('/api/library/uploads/begin',
      { name: item.file.name, kind, size: item.file.size }, controller.signal);
    if (!ticket.ok) return JSON.stringify(ticket);
    transfer.handle = ticket.handle;
    const response = await fetch('/api/library/uploads/' + encodeURIComponent(ticket.handle),
      { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' },
        body: item.file, signal: controller.signal });
    const receipt = await envelope(response);
    if (!response.ok || !receipt.ok) {
      await post('/api/library/uploads/cancel', { handle: ticket.handle }).catch(() => undefined);
      return failure(receipt.kind || receipt.code || 'upload_failed',
        receipt.message || '文件传输失败', item.file.name);
    }
    return JSON.stringify({ ok: true, handle: ticket.handle, name: item.file.name });
  } catch (error) {
    if (transfer.handle) await post('/api/library/uploads/cancel',
      { handle: transfer.handle }).catch(() => undefined);
    return failure(controller.signal.aborted ? 'cancelled' : 'transport_error',
      controller.signal.aborted ? '已取消文件传输' : String(error), item.file.name);
  } finally {
    active.delete(local_id);
    selected.delete(local_id);
    cancelled.delete(local_id);
  }
}

export async function cancelActiveTransfer(): Promise<string> {
  for (const id of selected.keys()) cancelled.add(id);
  selected.clear();
  for (const transfer of active.values()) {
    transfer.controller.abort();
    if (transfer.handle) await post('/api/library/uploads/cancel',
      { handle: transfer.handle }).catch(() => undefined);
  }
  return JSON.stringify({ ok: true, code: 'cancelled' });
}
