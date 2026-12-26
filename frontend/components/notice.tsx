/** Estado vazio ou aviso, com o próximo passo em `children`. */
export function Notice({ title, text, children }: {
  title: string;
  text: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-start gap-3 py-6">
      <h1 className="text-3xl">{title}</h1>
      <p className="max-w-prose text-muted">{text}</p>
      {children && <div className="mt-2 flex flex-wrap gap-3">{children}</div>}
    </div>
  );
}
