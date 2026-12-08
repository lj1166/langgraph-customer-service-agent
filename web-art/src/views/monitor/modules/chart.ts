// 监控页图表共用：明暗两套墨色、提示框样式（桑基图、热力图自己拼 echarts 用）
export const ink = (d: boolean) => ({ t: d ? '#ababba' : '#4d5875', l: d ? 'rgba(255,255,255,.08)' : 'rgba(30,50,110,.08)', bg: d ? '#161618' : '#fff', hi: d ? '#e3e3e8' : '#323251', o: d ? '#D9622B' : '#EE7B3C' })
export const tipStyle = (d: boolean) => ({ backgroundColor: ink(d).bg, borderColor: ink(d).l, textStyle: { color: ink(d).hi, fontSize: 12.5 }, extraCssText: 'border-radius:12px;box-shadow:0 12px 30px -12px rgba(30,50,110,.35)' })
// 统计卡图标底色（Tailwind 要见到完整类名）
export const BG: Record<string, string> = { '#4F7BF7': 'bg-[#4f7bf7]', '#EE7B3C': 'bg-[#ee7b3c]', '#7C88A6': 'bg-[#7c88a6]', '#12A594': 'bg-[#12a594]', '#8B5CF6': 'bg-[#8b5cf6]' }
