import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { createProfile, deleteProfile, updateProfile } from "../../api/profiles";
import { errorMessage } from "../../api/client";
import EmptyState from "../../components/EmptyState";
import Modal from "../../components/Modal";
import { SkeletonRow } from "../../components/Skeleton";
import { useProfile } from "../../context/ProfileContext";
import { t } from "../../i18n";
import Avatar from "./Avatar";
import { AVATAR_COLORS, DEFAULT_AVATAR } from "./avatars";
import styles from "./ProfilesPage.module.css";

function ColorPicker({ value, onChange }) {
  return (
    <div className={styles.colors} role="radiogroup" aria-label={t("profiles.avatarColor")}>
      {Object.keys(AVATAR_COLORS).map((key) => (
        <button
          key={key}
          type="button"
          role="radio"
          aria-checked={value === key}
          aria-label={t(`profiles.colors.${key}`)}
          title={t(`profiles.colors.${key}`)}
          className={value === key ? `${styles.swatch} ${styles.selected}` : styles.swatch}
          style={{ background: AVATAR_COLORS[key] }}
          onClick={() => onChange(key)}
        />
      ))}
    </div>
  );
}

function ProfileForm({ initial, onSubmit, onCancel, onDelete, pending, error }) {
  const [name, setName] = useState(initial?.name || "");
  const [avatar, setAvatar] = useState(initial?.avatar || DEFAULT_AVATAR);

  return (
    <form
      className={styles.form}
      onSubmit={(e) => {
        e.preventDefault();
        if (name.trim()) onSubmit({ name: name.trim(), avatar });
      }}
    >
      <input
        className={styles.input}
        value={name}
        maxLength={50}
        onChange={(e) => setName(e.target.value)}
        placeholder={t("profiles.namePlaceholder")}
        aria-label={t("profiles.namePlaceholder")}
        required
      />
      <ColorPicker value={avatar} onChange={setAvatar} />
      {error && (
        <div className={styles.error} role="alert">
          {error}
        </div>
      )}
      <div className={styles.actions}>
        <button type="submit" disabled={pending || !name.trim()}>
          {t("common.save")}
        </button>
        <button type="button" onClick={onCancel}>
          {t("common.cancel")}
        </button>
        {onDelete && (
          <button type="button" className={styles.danger} onClick={onDelete} disabled={pending}>
            {t("profiles.delete")}
          </button>
        )}
      </div>
    </form>
  );
}

export default function ProfilesPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { profilesQuery, selectProfile, profileId } = useProfile();
  const [managing, setManaging] = useState(false);
  const [editing, setEditing] = useState(null); // profile object, "new", or null

  const refresh = () => queryClient.invalidateQueries({ queryKey: ["profiles"] });
  const closeEditor = () => setEditing(null);

  const saveMutation = useMutation({
    mutationFn: (body) =>
      editing && editing !== "new" ? updateProfile(editing.id, body) : createProfile(body),
    onSuccess: () => {
      refresh();
      closeEditor();
    },
  });
  const deleteMutation = useMutation({
    mutationFn: (id) => deleteProfile(id),
    onSuccess: (_, id) => {
      if (String(id) === profileId) selectProfile(null);
      refresh();
      closeEditor();
    },
  });

  const profiles = profilesQuery.data || [];

  const choose = (profile) => {
    if (managing) {
      saveMutation.reset();
      setEditing(profile);
      return;
    }
    selectProfile(profile.id);
    queryClient.removeQueries({ predicate: (q) => q.queryKey[0] !== "profiles" });
    navigate("/", { replace: true });
  };

  const confirmDelete = () => {
    if (window.confirm(t("profiles.confirmDelete", { name: editing.name }))) {
      deleteMutation.mutate(editing.id);
    }
  };

  return (
    <div className={styles.page}>
      <h1>{t("profiles.title")}</h1>
      {profilesQuery.isPending && <SkeletonRow count={4} />}
      {profilesQuery.isError && (
        <EmptyState role="alert" title={t("common.error")}>
          <button type="button" onClick={() => profilesQuery.refetch()}>
            {t("common.retry")}
          </button>
        </EmptyState>
      )}
      {profilesQuery.isSuccess && profiles.length === 0 && (
        <EmptyState>{t("profiles.empty")}</EmptyState>
      )}
      <ul className={styles.list}>
        {profiles.map((profile) => (
          <li key={profile.id}>
            <button type="button" className={styles.profile} onClick={() => choose(profile)}>
              <Avatar profile={profile} size={96} />
              <span>{profile.name}</span>
              {managing && <small>{t("profiles.rename")}</small>}
            </button>
          </li>
        ))}
        <li>
          <button
            type="button"
            className={styles.profile}
            onClick={() => {
              saveMutation.reset();
              setEditing("new");
            }}
          >
            <span className={styles.plus} aria-hidden="true">
              +
            </span>
            <span>{t("profiles.add")}</span>
          </button>
        </li>
      </ul>
      <button type="button" onClick={() => setManaging((m) => !m)}>
        {managing ? t("profiles.done") : t("profiles.manage")}
      </button>

      {editing && (
        <Modal
          title={editing === "new" ? t("profiles.add") : t("profiles.rename")}
          onClose={closeEditor}
        >
          <ProfileForm
            key={editing === "new" ? "new" : editing.id}
            initial={editing === "new" ? null : editing}
            onSubmit={(body) => saveMutation.mutate(body)}
            onCancel={closeEditor}
            onDelete={editing === "new" ? undefined : confirmDelete}
            pending={saveMutation.isPending || deleteMutation.isPending}
            error={
              (saveMutation.isError && errorMessage(saveMutation.error, t("common.error"))) ||
              (deleteMutation.isError && errorMessage(deleteMutation.error, t("common.error"))) ||
              null
            }
          />
        </Modal>
      )}
    </div>
  );
}
