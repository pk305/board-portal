"use client";

import { useMutation } from "@apollo/client/react";
import { useState } from "react";

import { ErrorNote, Field } from "@/components/common";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { CreateFolderDocument } from "@/features/documents/data/__generated__/mutations.generated";

/** Radix Select items cannot use "": this stands in for the group-wide library (no board). */
export const GROUP_LIBRARY = "__group";

const CLASSIFICATIONS = [
  ["PUBLIC", "Public"], ["INTERNAL", "Internal"], ["CONFIDENTIAL", "Confidential"], ["RESTRICTED", "Strictly confidential (board only)"],
] as const;

/** Resource library folder (M04). Libraries offered are those the server says the viewer manages. */
export function NewFolderDialog({ libraries, onClose, onDone }: {
  libraries: { id: string; name: string }[];
  onClose: () => void;
  onDone: () => void;
}) {
  const [name, setName] = useState("");
  const [library, setLibrary] = useState(libraries[0]?.id ?? "");
  // S3: library folders default to Internal.
  const [classification, setClassification] = useState("INTERNAL");
  const [create, { loading, error }] = useMutation(CreateFolderDocument, { onCompleted: onDone });
  const ready = name.trim().length > 0 && !!library && !loading;

  return (
    <Dialog open onOpenChange={(o) => { if (!o && !loading) onClose(); }}>
      <DialogContent>
        <form className="space-y-4" onSubmit={(e) => {
          e.preventDefault();
          if (!ready) return;
          void create({ variables: { name: name.trim(), classification, boardId: library === GROUP_LIBRARY ? null : library } }).catch(() => {});
        }}>
          <DialogHeader>
            <DialogTitle>New folder</DialogTitle>
            <DialogDescription>Folders organise the resource library, for example charters, policies or the induction pack.</DialogDescription>
          </DialogHeader>
          <Field label="Name">
            <Input required maxLength={200} value={name} onChange={(e) => setName(e.target.value)} />
          </Field>
          <Field label="Library">
            <Select value={library} onValueChange={setLibrary}>
              <SelectTrigger aria-label="Library"><SelectValue /></SelectTrigger>
              <SelectContent>
                {libraries.map((l) => <SelectItem key={l.id} value={l.id}>{l.name}</SelectItem>)}
              </SelectContent>
            </Select>
          </Field>
          <Field label="Classification">
            <Select value={classification} onValueChange={setClassification}>
              <SelectTrigger aria-label="Classification"><SelectValue /></SelectTrigger>
              <SelectContent>
                {CLASSIFICATIONS.map(([v, l]) => <SelectItem key={v} value={v}>{l}</SelectItem>)}
              </SelectContent>
            </Select>
          </Field>
          <ErrorNote error={error} />
          <DialogFooter>
            <Button type="button" variant="outline" disabled={loading} onClick={onClose}>Cancel</Button>
            <Button type="submit" disabled={!ready}>Create folder</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
