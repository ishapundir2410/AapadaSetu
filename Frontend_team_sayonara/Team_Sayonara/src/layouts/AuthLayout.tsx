import { Outlet } from "react-router-dom";
import { ShieldAlert } from "lucide-react";
import { motion } from "framer-motion";

export default function AuthLayout() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50 flex items-center justify-center p-4 sm:p-8 relative overflow-hidden font-sans">
      {/* Background Elements */}
      <div className="absolute inset-0 z-0 bg-[linear-gradient(to_right,#80808012_1px,transparent_1px),linear-gradient(to_bottom,#80808012_1px,transparent_1px)] bg-[size:24px_24px]"></div>
      <div className="absolute left-0 right-0 top-0 -z-10 m-auto h-[310px] w-[310px] rounded-full bg-primary/20 opacity-20 blur-[100px]"></div>
      
      <div className="w-full max-w-4xl z-10 flex flex-col md:flex-row gap-8 items-center bg-slate-900/50 backdrop-blur-xl border border-slate-800 rounded-3xl p-6 sm:p-10 shadow-2xl">
        {/* Branding Section */}
        <motion.div 
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.8 }}
          className="w-full md:w-1/2 flex flex-col justify-center items-start space-y-6"
        >
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-blue-600/20 border border-blue-500/30 flex items-center justify-center">
              <ShieldAlert className="w-6 h-6 text-blue-500" />
            </div>
            <h1 className="text-3xl font-bold tracking-tight text-white">AapadaSetu</h1>
          </div>
          
          <div className="space-y-4 max-w-md">
            <h2 className="text-2xl sm:text-4xl font-bold leading-tight text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-indigo-400">
              National Disaster Response Platform
            </h2>
            <p className="text-slate-400 text-lg">
              AI-Powered Multi-Disaster Response & Resource Management Command Center.
            </p>
          </div>

          <div className="pt-8 border-t border-slate-800 w-full">
            <div className="flex items-center gap-4 text-sm text-slate-500 font-medium">
              <span className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
                Systems Operational
              </span>
              <span>|</span>
              <span>Govt. of India</span>
            </div>
          </div>
        </motion.div>

        {/* Form Section */}
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.2 }}
          className="w-full md:w-1/2 relative"
        >
          <div className="absolute -inset-1 bg-gradient-to-r from-blue-500 to-indigo-500 rounded-2xl blur opacity-20"></div>
          <div className="relative bg-slate-950/80 border border-slate-800 rounded-2xl shadow-xl overflow-hidden">
            <Outlet />
          </div>
        </motion.div>
      </div>
    </div>
  );
}
