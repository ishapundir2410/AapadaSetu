import { useState } from "react";
import { Button } from "@/components/ui/button";
import { MapPin, Loader2, CheckCircle } from "lucide-react";
import { useToast } from "@/hooks/use-toast";

interface LocationDetectorProps {
  onLocationDetected: (lat: number, lng: number) => void;
}

export default function LocationDetector({ onLocationDetected }: LocationDetectorProps) {
  const [isLocating, setIsLocating] = useState(false);
  const [hasLocated, setHasLocated] = useState(false);
  const { toast } = useToast();

  const handleDetectLocation = () => {
    setIsLocating(true);
    
    if (!navigator.geolocation) {
      toast({
        title: "Geolocation not supported",
        description: "Your browser doesn't support geolocation.",
        variant: "destructive"
      });
      setIsLocating(false);
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        onLocationDetected(position.coords.latitude, position.coords.longitude);
        setHasLocated(true);
        setIsLocating(false);
        toast({
          title: "Location detected successfully",
          description: `Lat: ${position.coords.latitude.toFixed(4)}, Lng: ${position.coords.longitude.toFixed(4)}`,
        });
      },
      (error) => {
        console.error("Geolocation error:", error);
        toast({
          title: "Location Access Denied",
          description: "Please enable location permissions in your browser.",
          variant: "destructive"
        });
        setIsLocating(false);
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
    );
  };

  return (
    <Button
      type="button"
      variant="outline"
      onClick={handleDetectLocation}
      disabled={isLocating || hasLocated}
      className={`w-full ${
        hasLocated 
          ? "border-green-500/50 bg-green-500/10 text-green-400 hover:bg-green-500/20 hover:text-green-300" 
          : "border-blue-500/30 bg-blue-500/5 text-blue-400 hover:bg-blue-500/10 hover:text-blue-300 hover:border-blue-500/50"
      }`}
    >
      {isLocating ? (
        <>
          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
          Detecting Current Location...
        </>
      ) : hasLocated ? (
        <>
          <CheckCircle className="w-4 h-4 mr-2" />
          Location Captured Successfully
        </>
      ) : (
        <>
          <MapPin className="w-4 h-4 mr-2" />
          Detect Current Location
        </>
      )}
    </Button>
  );
}
