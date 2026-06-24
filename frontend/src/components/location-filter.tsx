"use client";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

export type LocationFilterValue = "ALL" | "JO" | "SA";

interface LocationFilterProps {
  value: LocationFilterValue;
  onChange: (value: LocationFilterValue) => void;
}

export function LocationFilter({ value, onChange }: LocationFilterProps) {
  return (
    <Select value={value} onValueChange={(v) => onChange(v as LocationFilterValue)}>
      <SelectTrigger className="w-full sm:w-[200px]">
        <SelectValue placeholder="Location" />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value="ALL">🌍 All regions</SelectItem>
        <SelectItem value="JO">🇯🇴 Jordan</SelectItem>
        <SelectItem value="SA">🇸🇦 Saudi Arabia</SelectItem>
      </SelectContent>
    </Select>
  );
}
