import { useEffect, useState } from "react";
import { getUser, type UserInfo } from "./api";

/** Your name and picture, shared by the header, Today and Me. */
let current: UserInfo | null = null;
const listeners = new Set<(u: UserInfo) => void>();

export function setUser(u: UserInfo): void {
  current = u;
  listeners.forEach((l) => l(u));
}

export function useUser(): UserInfo | null {
  const [u, setU] = useState<UserInfo | null>(current);
  useEffect(() => {
    listeners.add(setU);
    if (!current) getUser().then(setUser).catch(() => {});
    return () => {
      listeners.delete(setU);
    };
  }, []);
  return u;
}

/** Shrink a picked image to a 256 px square JPEG (center crop) before upload. */
export function resizeImage(file: File, size = 256): Promise<string> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    const url = URL.createObjectURL(file);
    img.onload = () => {
      const s = Math.min(img.width, img.height);
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = size;
      const ctx = canvas.getContext("2d");
      if (!ctx) return reject(new Error("Canvas not available"));
      ctx.drawImage(img, (img.width - s) / 2, (img.height - s) / 2, s, s, 0, 0, size, size);
      URL.revokeObjectURL(url);
      resolve(canvas.toDataURL("image/jpeg", 0.88));
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error("That file isn't an image I can read."));
    };
    img.src = url;
  });
}
