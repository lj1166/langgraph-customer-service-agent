// 监控页图表共用：明暗两套墨色、提示框样式、指标块小折线
export const ink = (d: boolean) => ({ t: d ? '#ababba' : '#4d5875', l: d ? 'rgba(255,255,255,.08)' : 'rgba(30,50,110,.08)', bg: d ? '#161618' : '#fff', hi: d ? '#e3e3e8' : '#323251', o: d ? '#D9622B' : '#EE7B3C' })
export const tipStyle = (d: boolean) => ({ backgroundColor: ink(d).bg, borderColor: ink(d).l, textStyle: { color: ink(d).hi, fontSize: 12.5 }, extraCssText: 'border-radius:12px;box-shadow:0 12px 30px -12px rgba(30,50,110,.35)' })
export const spark = (l: number[]) => { const mx = Math.max(...l), mn = Math.min(...l); return l.map((v, i) => `${i ? 'L' : 'M'}${(i * 120) / (l.length - 1)} ${34 - ((v - mn) / (mx - mn || 1)) * 28}`).join(' ') }
