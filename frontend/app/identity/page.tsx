import { redirect } from "next/navigation";

export default function Page() {
  redirect("/estacion?dispositivo=est-bloque");
}
