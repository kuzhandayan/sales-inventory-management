const rupees = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })
const wholeRupees = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  maximumFractionDigits: 0,
})
const dateTime = new Intl.DateTimeFormat('en-IN', {
  day: 'numeric',
  month: 'short',
  hour: 'numeric',
  minute: '2-digit',
})
const shortDate = new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short' })

export const money = (value: string | number) => rupees.format(Number(value))
export const moneyShort = (value: string | number) => wholeRupees.format(Number(value))
export const count = (value: number) => value.toLocaleString('en-IN')
export const formatDateTime = (iso: string) => dateTime.format(new Date(iso))
/** For plain dates like "2026-12-15", which must not shift with the time zone. */
export const formatDay = (day: string) => shortDate.format(new Date(`${day}T00:00:00`))
export const plural = (n: number, word: string) => `${count(n)} ${word}${n === 1 ? '' : 's'}`
