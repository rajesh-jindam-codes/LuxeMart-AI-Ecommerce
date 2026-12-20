import { motion } from 'framer-motion'
import Header from './Header'
import Footer from './Footer'
import ChatAssistant from './ChatAssistant'

export default function Layout({ children }) {
  return (
    <div className="min-h-screen flex flex-col">
      <Header />
      <motion.main
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
        className="flex-1 pt-[72px]"
      >
        {children}
      </motion.main>
      <Footer />
      <ChatAssistant />
    </div>
  )
}