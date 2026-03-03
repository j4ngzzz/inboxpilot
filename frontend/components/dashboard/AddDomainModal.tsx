"use client";

import { Modal } from "@/components/ui/Modal";
import { DomainInput } from "@/components/ui/DomainInput";
import { ErrorAlert } from "@/components/ui/ErrorAlert";
import { useRegisterDomain } from "@/hooks/useRegisterDomain";

interface AddDomainModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function AddDomainModal({ isOpen, onClose }: AddDomainModalProps) {
  const { mutateAsync, isPending, error } = useRegisterDomain();

  const handleSubmit = async (domain: string) => {
    try {
      await mutateAsync(domain);
      onClose();
    } catch {
      // Error shown below
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Add a domain">
      <div className="space-y-4">
        <p className="text-sm" style={{ color: "var(--color-text-secondary)" }}>
          Enter a domain to start monitoring its email deliverability.
        </p>
        {error && (
          <ErrorAlert message={(error as Error).message} dismissible={false} />
        )}
        <DomainInput
          onSubmit={(d) => { void handleSubmit(d); }}
          isLoading={isPending}
          buttonLabel="Add domain"
        />
      </div>
    </Modal>
  );
}
