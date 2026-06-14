import { motion } from "framer-motion";

interface StepperProps {
  currentStep: number;
  totalSteps: number;
}

export default function Stepper({ currentStep, totalSteps }: StepperProps) {
  return (
    <div className="w-full flex items-center justify-between relative mb-8">
      {/* Background track */}
      <div className="absolute left-0 top-1/2 -translate-y-1/2 w-full h-1 bg-slate-800 rounded-full z-0"></div>
      
      {/* Active track */}
      <motion.div 
        className="absolute left-0 top-1/2 -translate-y-1/2 h-1 bg-blue-500 rounded-full z-0"
        initial={{ width: "0%" }}
        animate={{ width: `${(currentStep / (totalSteps - 1)) * 100}%` }}
        transition={{ duration: 0.4, ease: "easeInOut" }}
      ></motion.div>

      {/* Steps */}
      {Array.from({ length: totalSteps }).map((_, idx) => (
        <div key={idx} className="relative z-10 flex flex-col items-center">
          <motion.div 
            className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold border-2 transition-colors duration-300 ${
              idx < currentStep 
                ? "bg-blue-600 border-blue-600 text-white" 
                : idx === currentStep
                ? "bg-slate-900 border-blue-500 text-blue-400 shadow-[0_0_10px_rgba(59,130,246,0.5)]"
                : "bg-slate-900 border-slate-700 text-slate-500"
            }`}
          >
            {idx < currentStep ? "✓" : idx + 1}
          </motion.div>
        </div>
      ))}
    </div>
  );
}
