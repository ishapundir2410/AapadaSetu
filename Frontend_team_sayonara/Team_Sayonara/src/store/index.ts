import { create } from 'zustand';

export type Role = 'user' | 'admin' | null;

interface User {
  id: string;
  name: string;
  role: Role;
  district?: string;
  category?: string;
  isOnboarded?: boolean;
}

interface AppState {
  user: User | null;
  isAuthenticated: boolean;
  login: (userData: User) => void;
  logout: () => void;
  updateUser: (userData: Partial<User>) => void;
}

export const useAppStore = create<AppState>((set) => ({
  user: null,
  isAuthenticated: false,
  login: (userData) => set({ user: userData, isAuthenticated: true }),
  logout: () => set({ user: null, isAuthenticated: false }),
  updateUser: (userData) => set((state) => ({ user: state.user ? { ...state.user, ...userData } : null })),
}));
