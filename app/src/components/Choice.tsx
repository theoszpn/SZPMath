// Small choice controls: Segmented, Switch, Checkbox, Radio group.
import type { ReactNode } from "react";
import { cx } from "./cx";
import styles from "./Choice.module.css";

export interface Option<T extends string> {
  value: T;
  label: ReactNode;
  disabled?: boolean;
}

export function Segmented<T extends string>(props: { options: Option<T>[]; value: T; onChange: (value: T) => void; label: string; size?: "s" | "m" }) {
  const index = Math.max(0, props.options.findIndex((o) => o.value === props.value));
  return (
    <div
      className={cx(styles.segmented, props.size === "s" && styles.small)}
      role="radiogroup"
      aria-label={props.label}
      style={{ "--count": props.options.length, "--index": index } as React.CSSProperties}
    >
      <span className={styles.thumb} aria-hidden />
      {props.options.map((option) => (
        <button
          key={option.value}
          type="button"
          role="radio"
          aria-checked={option.value === props.value}
          disabled={option.disabled}
          className={styles.segment}
          onClick={() => props.onChange(option.value)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

export function Switch(props: { checked: boolean; onChange: (checked: boolean) => void; label: ReactNode; disabled?: boolean }) {
  return (
    <label className={styles.row}>
      <button
        type="button"
        role="switch"
        aria-checked={props.checked}
        disabled={props.disabled}
        className={styles.switch}
        onClick={() => props.onChange(!props.checked)}
      >
        <span className={styles.knob} />
      </button>
      <span>{props.label}</span>
    </label>
  );
}

export function Checkbox(props: { checked: boolean; onChange: (checked: boolean) => void; label: ReactNode; disabled?: boolean }) {
  return (
    <label className={styles.row}>
      <input
        type="checkbox"
        className={styles.checkbox}
        checked={props.checked}
        disabled={props.disabled}
        onChange={(event) => props.onChange(event.target.checked)}
      />
      <span>{props.label}</span>
    </label>
  );
}

export function RadioGroup<T extends string>(props: { options: Option<T>[]; value: T; onChange: (value: T) => void; name: string; label: string }) {
  return (
    <div className={styles.radioGroup} role="radiogroup" aria-label={props.label}>
      {props.options.map((option) => (
        <label key={option.value} className={styles.row}>
          <input
            type="radio"
            className={styles.radio}
            name={props.name}
            checked={option.value === props.value}
            disabled={option.disabled}
            onChange={() => props.onChange(option.value)}
          />
          <span>{option.label}</span>
        </label>
      ))}
    </div>
  );
}
