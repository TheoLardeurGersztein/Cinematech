import { avatarColor } from "./avatars";
import styles from "./Avatar.module.css";

export default function Avatar({ profile, size = 40 }) {
  const name = profile?.name || "?";
  return (
    <span
      className={styles.avatar}
      style={{
        background: avatarColor(profile?.avatar),
        width: size,
        height: size,
        fontSize: size * 0.5,
      }}
      aria-hidden="true"
    >
      {name.charAt(0).toUpperCase()}
    </span>
  );
}
