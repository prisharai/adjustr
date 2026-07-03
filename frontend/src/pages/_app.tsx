import '@/styles/globals.css'
import type { AppProps } from 'next/app'
import { Cormorant_Garamond, Lora } from 'next/font/google'

const lora = Lora({ subsets: ['latin'] })
const cormorant = Cormorant_Garamond({
  subsets: ['latin'],
  weight: ['500', '600', '700'],
  variable: '--font-display',
})

export default function App({ Component, pageProps }: AppProps) {
  return (
    <div className={`${lora.className} ${cormorant.variable}`}>
      <Component {...pageProps} />
    </div>
  )
}
