import { useState } from 'react'
import { Alert } from 'react-bootstrap'
import FormModal from './FormModal'

// Simple yes / no dialog. Extra props (title, submitLabel, variant) go to FormModal.
// If onConfirm fails (such as "Only a planned session can be cancelled."), the dialog stays open and says why.
export default function ConfirmModal({ show, onClose, onConfirm, children, ...modalProps }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await onConfirm()
    } catch (err) {
      setError(err?.message || 'Something went wrong. Please try again.')
      return
    } finally {
      setBusy(false)
    }
    onClose()
  }
  return (
    <FormModal show={show} onClose={onClose} onExited={() => setError('')} onSubmit={submit} busy={busy} ok={!error} {...modalProps}>
      {error && <Alert variant="danger">{error}</Alert>}
      {children}
    </FormModal>
  )
}
