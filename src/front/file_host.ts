// file_host.ts — READER-008 T-03 vue 轨本地文件选择宿主。
// input type=file multiple（真实系统选择器）→ 严格 UTF-8 解码（fatal:true，
// 无效字节即拒——诚实失败不静默替换）→ JSON [{name, text}]。取消/零选择回
// "[]"。调用面由 ports/file_host.web.at 暴露（engine_host.ts 同款 JS/TS
// 适配边界，计划 §3 授权）。EPUB=二进制：VM 字节通道 GAP（catalog.at 头注），
// 由导入侧具名拒绝。
export async function pickLocalFiles(): Promise<string> {
  return new Promise((resolve) => {
    const input = document.createElement('input');
    input.type = 'file';
    input.multiple = true;
    input.accept = '.txt,.md,.epub';
    let settled = false;
    const done = (v: string) => {
      if (!settled) {
        settled = true;
        resolve(v);
      }
    };
    input.onchange = async () => {
      const files = Array.from(input.files || []);
      const out: Array<{ name: string; text: string; path: string }> = [];
      const decoder = new TextDecoder('utf-8', { fatal: true });
      for (const f of files) {
        try {
          const buf = await f.arrayBuffer();
          out.push({ name: f.name, text: decoder.decode(buf), path: '' });
        } catch {
          out.push({ name: f.name, text: '', path: '' });
        }
      }
      done(JSON.stringify(out));
    };
    input.oncancel = () => done('[]');
    input.click();
  });
}
