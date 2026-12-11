// Text-like fields: TextField, NumberField, Select, Slider, and the Field wrapper (label + message).
import { ChevronDown } from "lucide-react";
import type { InputHTMLAttributes, ReactNode } from "react";
import { cx } from "./cx";
import styles from "./Field.module.css";

export function Field(props: { label?: ReactNode; hint?: ReactNode; error?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <div className={cx(styles.field, props.className)}>
      {props.label && <span className={styles.label}>{props.label}</span>}
      {props.children}
      {props.error ? (
        <span className={styles.error} role="alert">
          {props.error}
        </span>
      ) : (
        props.hint && <span className={styles.hint}>{props.hint}</span>
      )}
    </div>
  );
}

export interface TextFieldProps extends Omit<InputHTMLAttributes<HTMLInputElement>, "onChange" | "prefix"> {
  value: string;
  onChange: (value: string) => void;
  invalid?: boolean;
  prefix?: ReactNode;
  suffix?: ReactNode;
  mono?: boolean;
}

export function TextField({ value, onChange, invalid, prefix, suffix, mono, className, ...rest }: TextFieldProps) {
  return (
    <span className={cx(styles.control, invalid && styles.invalid, className)}>
      {prefix && <span className={styles.affix}>{prefix}</span>}
      <input
        className={cx(styles.input, mono && styles.mono)}
        value={value}
        aria-invalid={invalid || undefined}
        spellCheck={false}
        autoComplete="off"
        onChange={(event) => onChange(event.target.value)}
        {...rest}
      />
      {suffix && <span className={styles.affix}>{suffix}</span>}
    </span>
  );
}

/** Numbers are typed as text (fractions and decimal commas are valid) and validated by the caller. */
export function NumberField(props: TextFieldProps) {
  return <TextField inputMode="decimal" {...props} className={cx(styles.number, props.className)} />;
}

export function Select<T extends string>(props: { value: T; onChange: (value: T) => void; options: { value: T; label: string }[]; label: string }) {
  return (
    <span className={cx(styles.control, styles.select)}>
      <select className={styles.input} aria-label={props.label} value={props.value} onChange={(event) => props.onChange(event.target.value as T)}>
        {props.options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
      <ChevronDown className={styles.chevron} aria-hidden />
    </span>
  );
}

export function Slider(props: { value: number; min: number; max: number; step?: number; onChange: (value: number) => void; label: string }) {
  const ratio = (props.value - props.min) / (props.max - props.min || 1);
  return (
    <input
      type="range"
      className={styles.slider}
      aria-label={props.label}
      min={props.min}
      max={props.max}
      step={props.step ?? "any"}
      value={props.value}
      style={{ "--ratio": ratio } as React.CSSProperties}
      onChange={(event) => props.onChange(Number(event.target.value))}
    />
  );
}
