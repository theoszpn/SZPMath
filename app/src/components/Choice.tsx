// Small choice controls: Segmented, Switch, Checkbox, Radio group.
import type { KeyboardEvent, ReactNode } from "react";
import { cx } from "./cx";
import styles from "./Choice.module.css";

export interface Option<T extends string> {
  value: T;
  label: ReactNode;
  disabled?: boolean;
}

export function Segmented<T extends string>(props: { options: Option<T>[]; value: T; onChange: (value: T) => void; label: string; size?: "s" | "m" }) {
  const index = Math.max(0, props.options.findIndex((o) => o.value === props.value));
  // One Tab stop for the group, on the chosen segment; the arrow keys move the choice, as in a group of radio buttons.
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const enabled = props.options.map((option, i) => (option.disabled ? -1 : i)).filter((i) => i >= 0);
    const at = enabled.indexOf(index);
    const to =
      event.key === "ArrowRight" || event.key === "ArrowDown" ? enabled[(at + 1) % enabled.length]
      : event.key === "ArrowLeft" || event.key === "ArrowUp" ? enabled[(at - 1 + enabled.length) % enabled.length]
      : event.key === "Home" ? enabled[0]
      : event.key === "End" ? enabled[enabled.length - 1]
      : undefined;
    if (to === undefined || enabled.length === 0) return;
    event.preventDefault();
    if (to !== index) props.onChange(props.options[to]!.value);
    event.currentTarget.querySelectorAll<HTMLButtonElement>('[role="radio"]')[to]?.focus();
  };
  return (
    <div
      className={cx(styles.segmented, props.size === "s" && styles.small)}
      role="radiogroup"
      aria-label={props.label}
      style={{ "--count": props.options.length, "--index": index } as React.CSSProperties}
      onKeyDown={onKeyDown}
    >
      <span className={styles.thumb} aria-hidden />
      {props.options.map((option) => (
        <button
          key={option.value}
          type="button"
          role="radio"
          aria-checked={option.value === props.value}
          tabIndex={props.options[index] === option ? 0 : -1}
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
