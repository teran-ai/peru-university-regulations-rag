import { Overview } from "@/features/overview";
import { getDemoData } from "@/shared/data";

export default function HomePage() {
  return <Overview data={getDemoData()} />;
}
