// The one drawn tree: boxes joined by branches, from the root down (a decision tree). It draws what
// it is given and computes nothing. A wide tree scrolls inside its own box.
import type { ReactNode } from "react";
import styles from "./Tree.module.css";

export interface TreeNode {
  id: string;
  /** `null` for the root. */
  parent: string | null;
  name: ReactNode;
  /** Written on the branch that leads to this node. */
  branch?: ReactNode;
  /** The lines of the box. */
  lines: ReactNode[];
  leaf: boolean;
  /** On the path being followed. */
  marked?: boolean;
}

export function TreeDisplay({ nodes, label }: { nodes: TreeNode[]; label: string }) {
  const childrenOf = (id: string | null) => nodes.filter((node) => node.parent === id);
  const draw = (node: TreeNode): ReactNode => {
    const children = childrenOf(node.id);
    return (
      <li key={node.id} className={styles.item} data-marked={node.marked || undefined}>
        {node.branch !== undefined && <span className={styles.branch}>{node.branch}</span>}
        <div className={styles.node} data-node={node.id} data-leaf={node.leaf || undefined} data-marked={node.marked || undefined}>
          <span className={styles.name}>{node.name}</span>
          {node.lines.map((line, i) => (
            <span key={i} className={styles.line}>
              {line}
            </span>
          ))}
        </div>
        {children.length > 0 && (
          <ul className={styles.children} data-marked={(node.marked && children.some((child) => child.marked)) || undefined}>
            {children.map(draw)}
          </ul>
        )}
      </li>
    );
  };
  return (
    <figure className={styles.tree} data-testid="tree" aria-label={label} data-scroll>
      <ul className={styles.root}>{childrenOf(null).map(draw)}</ul>
    </figure>
  );
}
