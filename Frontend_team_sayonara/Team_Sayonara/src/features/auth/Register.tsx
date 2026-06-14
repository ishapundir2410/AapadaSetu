import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { motion, AnimatePresence } from "framer-motion";
import { useAppStore } from "@/store";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ShieldPlus, ArrowRight, ArrowLeft, Loader2, CheckCircle } from "lucide-react";
import { useToast } from "@/hooks/use-toast";
import Stepper from "@/components/auth/Stepper";
import LocationDetector from "@/components/auth/LocationDetector";

import { 
  registerSchema, locationSchema, emergencySchema, 
  disasterProfileSchema, specialAssistanceSchema, safetyPreferencesSchema 
} from "./schema";

const TOTAL_STEPS = 7;

export default function Register() {
  const navigate = useNavigate();
  const login = useAppStore((state) => state.login);
  const { toast } = useToast();
  
  const [currentStep, setCurrentStep] = useState(0);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formData, setFormData] = useState<any>({});

  const nextStep = () => setCurrentStep((prev) => Math.min(prev + 1, TOTAL_STEPS - 1));
  const prevStep = () => setCurrentStep((prev) => Math.max(prev - 1, 0));

  // Forms for each step
  const formStep1 = useForm({ resolver: zodResolver(registerSchema) });
  const formStep2 = useForm({ resolver: zodResolver(locationSchema) });
  const formStep3 = useForm({ resolver: zodResolver(emergencySchema) });
  const formStep4 = useForm({ 
    resolver: zodResolver(disasterProfileSchema),
    defaultValues: { disasters: [] }
  });
  const formStep5 = useForm({ 
    resolver: zodResolver(specialAssistanceSchema),
    defaultValues: { assistanceGroups: [] }
  });
  const formStep6 = useForm({ resolver: zodResolver(safetyPreferencesSchema) });

  const handleStepSubmit = (data: any) => {
    setFormData((prev: any) => ({ ...prev, ...data }));
    nextStep();
  };

  const handleFinalSubmit = () => {
    setIsSubmitting(true);
    // Simulate API registration
    setTimeout(() => {
      login({
        id: formData.username || "new_user",
        name: formData.fullName || "Citizen Node",
        role: "user",
        district: formData.district || "Registered District"
      });
      
      toast({
        title: "Registration Successful",
        description: "Welcome to AapadaSetu. Secure access granted.",
      });
      
      setIsSubmitting(false);
      navigate('/citizen');
    }, 1500);
  };

  const slideVariants = {
    hidden: { opacity: 0, x: 50 },
    visible: { opacity: 1, x: 0 },
    exit: { opacity: 0, x: -50 }
  };

  const renderStepContent = () => {
    switch (currentStep) {
      case 0:
        return (
          <form onSubmit={formStep1.handleSubmit((d) => handleStepSubmit(d))} className="space-y-4">
            <h3 className="text-xl font-bold text-white mb-4">Account Information</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="fullName" className="text-slate-300">Full Name</Label>
                <Input id="fullName" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep1.register("fullName")} />
                {formStep1.formState.errors.fullName && <p className="text-red-400 text-xs">{formStep1.formState.errors.fullName.message?.toString()}</p>}
              </div>
              <div className="space-y-2">
                <Label htmlFor="username" className="text-slate-300">Username</Label>
                <Input id="username" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep1.register("username")} />
                {formStep1.formState.errors.username && <p className="text-red-400 text-xs">{formStep1.formState.errors.username.message?.toString()}</p>}
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="email" className="text-slate-300">Email Address</Label>
              <Input id="email" type="email" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep1.register("email")} />
              {formStep1.formState.errors.email && <p className="text-red-400 text-xs">{formStep1.formState.errors.email.message?.toString()}</p>}
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="password" className="text-slate-300">Password</Label>
                <Input id="password" type="password" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep1.register("password")} />
                {formStep1.formState.errors.password && <p className="text-red-400 text-xs">{formStep1.formState.errors.password.message?.toString()}</p>}
              </div>
              <div className="space-y-2">
                <Label htmlFor="confirmPassword" className="text-slate-300">Confirm Password</Label>
                <Input id="confirmPassword" type="password" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep1.register("confirmPassword")} />
                {formStep1.formState.errors.confirmPassword && <p className="text-red-400 text-xs">{formStep1.formState.errors.confirmPassword.message?.toString()}</p>}
              </div>
            </div>
            <div className="pt-4 flex justify-end">
              <Button type="submit" className="bg-blue-600 hover:bg-blue-500">Next Step <ArrowRight className="w-4 h-4 ml-2" /></Button>
            </div>
          </form>
        );
      case 1:
        return (
          <form onSubmit={formStep2.handleSubmit((d) => handleStepSubmit(d))} className="space-y-4">
            <h3 className="text-xl font-bold text-white mb-4">Location Information</h3>
            <LocationDetector 
              onLocationDetected={(lat, lng) => {
                formStep2.setValue("latitude", lat);
                formStep2.setValue("longitude", lng);
              }} 
            />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
              <div className="space-y-2">
                <Label htmlFor="country" className="text-slate-300">Country</Label>
                <Input id="country" className="bg-slate-900 border-slate-700 text-slate-100" defaultValue="India" {...formStep2.register("country")} />
                {formStep2.formState.errors.country && <p className="text-red-400 text-xs">{formStep2.formState.errors.country.message?.toString()}</p>}
              </div>
              <div className="space-y-2">
                <Label htmlFor="state" className="text-slate-300">State</Label>
                <Input id="state" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep2.register("state")} />
                {formStep2.formState.errors.state && <p className="text-red-400 text-xs">{formStep2.formState.errors.state.message?.toString()}</p>}
              </div>
              <div className="space-y-2">
                <Label htmlFor="district" className="text-slate-300">District</Label>
                <Input id="district" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep2.register("district")} />
                {formStep2.formState.errors.district && <p className="text-red-400 text-xs">{formStep2.formState.errors.district.message?.toString()}</p>}
              </div>
              <div className="space-y-2">
                <Label htmlFor="city" className="text-slate-300">City / Village</Label>
                <Input id="city" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep2.register("city")} />
                {formStep2.formState.errors.city && <p className="text-red-400 text-xs">{formStep2.formState.errors.city.message?.toString()}</p>}
              </div>
              <div className="space-y-2">
                <Label htmlFor="pincode" className="text-slate-300">Pincode</Label>
                <Input id="pincode" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep2.register("pincode")} />
                {formStep2.formState.errors.pincode && <p className="text-red-400 text-xs">{formStep2.formState.errors.pincode.message?.toString()}</p>}
              </div>
            </div>
            <div className="pt-4 flex justify-between">
              <Button type="button" variant="outline" onClick={prevStep} className="border-slate-700 text-slate-300 hover:bg-slate-800"><ArrowLeft className="w-4 h-4 mr-2" /> Back</Button>
              <Button type="submit" className="bg-blue-600 hover:bg-blue-500">Next Step <ArrowRight className="w-4 h-4 ml-2" /></Button>
            </div>
          </form>
        );
      case 2:
        return (
          <form onSubmit={formStep3.handleSubmit((d) => handleStepSubmit(d))} className="space-y-4">
            <h3 className="text-xl font-bold text-white mb-4">Emergency Information</h3>
            <div className="space-y-2">
              <Label htmlFor="emergencyContactName" className="text-slate-300">Emergency Contact Name</Label>
              <Input id="emergencyContactName" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep3.register("emergencyContactName")} />
              {formStep3.formState.errors.emergencyContactName && <p className="text-red-400 text-xs">{formStep3.formState.errors.emergencyContactName.message?.toString()}</p>}
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="emergencyContactNumber" className="text-slate-300">Emergency Contact Number</Label>
                <Input id="emergencyContactNumber" type="tel" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep3.register("emergencyContactNumber")} />
                {formStep3.formState.errors.emergencyContactNumber && <p className="text-red-400 text-xs">{formStep3.formState.errors.emergencyContactNumber.message?.toString()}</p>}
              </div>
              <div className="space-y-2">
                <Label htmlFor="relationship" className="text-slate-300">Relationship</Label>
                <Input id="relationship" placeholder="e.g. Father, Mother, Spouse" className="bg-slate-900 border-slate-700 text-slate-100" {...formStep3.register("relationship")} />
                {formStep3.formState.errors.relationship && <p className="text-red-400 text-xs">{formStep3.formState.errors.relationship.message?.toString()}</p>}
              </div>
            </div>
            <div className="pt-4 flex justify-between">
              <Button type="button" variant="outline" onClick={prevStep} className="border-slate-700 text-slate-300 hover:bg-slate-800"><ArrowLeft className="w-4 h-4 mr-2" /> Back</Button>
              <Button type="submit" className="bg-blue-600 hover:bg-blue-500">Next Step <ArrowRight className="w-4 h-4 ml-2" /></Button>
            </div>
          </form>
        );
      case 3:
        return (
          <form onSubmit={formStep4.handleSubmit((d) => handleStepSubmit(d))} className="space-y-4">
            <h3 className="text-xl font-bold text-white mb-4">Disaster Profile</h3>
            <p className="text-sm text-slate-400 mb-4">Which disasters are most relevant to your region?</p>
            <div className="grid grid-cols-2 gap-3">
              {['Flood', 'Earthquake', 'Tsunami', 'Cyclone / Typhoon', 'Heavy Rainfall'].map(disaster => (
                <div key={disaster} className="flex items-center space-x-2 bg-slate-900/50 p-3 rounded-lg border border-slate-800">
                  <input type="checkbox" id={disaster} value={disaster} className="rounded border-slate-700 bg-slate-900 text-blue-500 h-4 w-4" {...formStep4.register("disasters")} />
                  <Label htmlFor={disaster} className="text-slate-300 cursor-pointer">{disaster}</Label>
                </div>
              ))}
            </div>
            {formStep4.formState.errors.disasters && <p className="text-red-400 text-xs mt-2">{formStep4.formState.errors.disasters.message?.toString()}</p>}
            <div className="pt-4 flex justify-between">
              <Button type="button" variant="outline" onClick={prevStep} className="border-slate-700 text-slate-300 hover:bg-slate-800"><ArrowLeft className="w-4 h-4 mr-2" /> Back</Button>
              <Button type="submit" className="bg-blue-600 hover:bg-blue-500">Next Step <ArrowRight className="w-4 h-4 ml-2" /></Button>
            </div>
          </form>
        );
      case 4:
        return (
          <form onSubmit={formStep5.handleSubmit((d) => handleStepSubmit(d))} className="space-y-4">
            <h3 className="text-xl font-bold text-white mb-4">Special Assistance Profile</h3>
            <p className="text-sm text-slate-400 mb-4">This information helps emergency prioritization.</p>
            <div className="grid grid-cols-2 gap-3">
              {['Senior Citizen', 'Differently Abled', 'Pregnant', 'Child Below 5 in Household', 'None'].map(group => (
                <div key={group} className="flex items-center space-x-2 bg-slate-900/50 p-3 rounded-lg border border-slate-800">
                  <input type="checkbox" id={group} value={group} className="rounded border-slate-700 bg-slate-900 text-blue-500 h-4 w-4" {...formStep5.register("assistanceGroups")} />
                  <Label htmlFor={group} className="text-slate-300 cursor-pointer">{group}</Label>
                </div>
              ))}
            </div>
            {formStep5.formState.errors.assistanceGroups && <p className="text-red-400 text-xs mt-2">{formStep5.formState.errors.assistanceGroups.message?.toString()}</p>}
            <div className="pt-4 flex justify-between">
              <Button type="button" variant="outline" onClick={prevStep} className="border-slate-700 text-slate-300 hover:bg-slate-800"><ArrowLeft className="w-4 h-4 mr-2" /> Back</Button>
              <Button type="submit" className="bg-blue-600 hover:bg-blue-500">Next Step <ArrowRight className="w-4 h-4 ml-2" /></Button>
            </div>
          </form>
        );
      case 5:
        return (
          <form onSubmit={formStep6.handleSubmit((d) => handleStepSubmit(d))} className="space-y-4">
            <h3 className="text-xl font-bold text-white mb-4">Safety Preferences</h3>
            <div className="space-y-4">
              <div className="space-y-2">
                <Label className="text-slate-300">Preferred Alert Method</Label>
                <div className="flex flex-col gap-2">
                  {['In-App Notifications', 'Email Notifications', 'Both'].map(method => (
                    <div key={method} className="flex items-center space-x-2">
                      <input type="radio" id={method} value={method} className="text-blue-500 bg-slate-900 border-slate-700" {...formStep6.register("alertMethod")} />
                      <Label htmlFor={method} className="text-slate-400 cursor-pointer">{method}</Label>
                    </div>
                  ))}
                </div>
                {formStep6.formState.errors.alertMethod && <p className="text-red-400 text-xs mt-1">{formStep6.formState.errors.alertMethod.message?.toString()}</p>}
              </div>

              <div className="space-y-2 pt-2">
                <Label className="text-slate-300">Preferred Evacuation Preference</Label>
                <div className="flex flex-col gap-2">
                  {['Nearest Shelter', 'Nearest Hospital', 'Fastest Safe Route'].map(pref => (
                    <div key={pref} className="flex items-center space-x-2">
                      <input type="radio" id={pref} value={pref} className="text-blue-500 bg-slate-900 border-slate-700" {...formStep6.register("evacuationPreference")} />
                      <Label htmlFor={pref} className="text-slate-400 cursor-pointer">{pref}</Label>
                    </div>
                  ))}
                </div>
                {formStep6.formState.errors.evacuationPreference && <p className="text-red-400 text-xs mt-1">{formStep6.formState.errors.evacuationPreference.message?.toString()}</p>}
              </div>
            </div>
            <div className="pt-6 flex justify-between">
              <Button type="button" variant="outline" onClick={prevStep} className="border-slate-700 text-slate-300 hover:bg-slate-800"><ArrowLeft className="w-4 h-4 mr-2" /> Back</Button>
              <Button type="submit" className="bg-blue-600 hover:bg-blue-500">Review Summary <ArrowRight className="w-4 h-4 ml-2" /></Button>
            </div>
          </form>
        );
      case 6:
        return (
          <div className="space-y-6">
            <h3 className="text-xl font-bold text-white mb-4">Review Profile Summary</h3>
            
            <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 space-y-4">
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <p className="text-slate-500">Name</p>
                  <p className="text-slate-200 font-medium">{formData.fullName}</p>
                </div>
                <div>
                  <p className="text-slate-500">Username</p>
                  <p className="text-slate-200 font-medium">{formData.username}</p>
                </div>
                <div className="col-span-2">
                  <p className="text-slate-500">Location</p>
                  <p className="text-slate-200 font-medium">{formData.city}, {formData.district}, {formData.state}</p>
                </div>
                <div>
                  <p className="text-slate-500">Emergency Contact</p>
                  <p className="text-slate-200 font-medium">{formData.emergencyContactName} ({formData.relationship})</p>
                  <p className="text-slate-400">{formData.emergencyContactNumber}</p>
                </div>
                <div>
                  <p className="text-slate-500">Safety Preferences</p>
                  <p className="text-slate-200 font-medium">{formData.alertMethod}</p>
                  <p className="text-slate-400">{formData.evacuationPreference}</p>
                </div>
                <div className="col-span-2 border-t border-slate-800 pt-3">
                  <p className="text-slate-500 mb-1">Disaster Interests</p>
                  <div className="flex flex-wrap gap-2">
                    {formData.disasters?.map((d: string) => (
                      <span key={d} className="px-2 py-1 bg-red-500/10 text-red-400 text-xs rounded-md border border-red-500/20">{d}</span>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            <div className="pt-4 flex justify-between">
              <Button type="button" variant="outline" onClick={prevStep} disabled={isSubmitting} className="border-slate-700 text-slate-300 hover:bg-slate-800">
                <ArrowLeft className="w-4 h-4 mr-2" /> Back
              </Button>
              <Button onClick={handleFinalSubmit} disabled={isSubmitting} className="bg-green-600 hover:bg-green-500 shadow-[0_0_15px_rgba(22,163,74,0.3)]">
                {isSubmitting ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <CheckCircle className="w-4 h-4 mr-2" />}
                {isSubmitting ? "Creating Profile..." : "Create Account"}
              </Button>
            </div>
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <div className="p-8 w-full">
      <div className="flex flex-col items-center justify-center space-y-4 mb-8">
        <div className="w-16 h-16 bg-blue-500/10 rounded-full flex items-center justify-center border border-blue-500/30">
          <ShieldPlus className="w-8 h-8 text-blue-500" />
        </div>
        <div className="text-center">
          <h2 className="text-2xl font-bold tracking-tight text-white">Citizen Registration</h2>
          <p className="text-slate-400 text-sm mt-1">Enroll in the National Disaster Response Platform</p>
        </div>
      </div>

      <Stepper currentStep={currentStep} totalSteps={TOTAL_STEPS} />

      <div className="mt-8 relative overflow-hidden min-h-[350px]">
        <AnimatePresence mode="wait">
          <motion.div
            key={currentStep}
            variants={slideVariants}
            initial="hidden"
            animate="visible"
            exit="exit"
            transition={{ duration: 0.3 }}
          >
            {renderStepContent()}
          </motion.div>
        </AnimatePresence>
      </div>

      <div className="text-center mt-8 pt-4 border-t border-slate-800">
        <p className="text-sm text-slate-400">
          Already have an account?{" "}
          <Link to="/login" className="text-blue-400 hover:text-blue-300 font-medium hover:underline transition-colors">
            Login here
          </Link>
        </p>
      </div>
    </div>
  );
}
