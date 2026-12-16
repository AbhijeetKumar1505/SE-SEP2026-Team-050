import { Button, Form, Modal } from 'react-bootstrap'
import ProgressButton from './ProgressButton'

// Modal wrapper around a form. Pass onSubmit={handleSubmit(...)} from React Hook Form.
// The submit button turns into a progress bar while `busy`; pass ok={false} when the submit failed.
export default function FormModal({
  show,
  title,
  submitLabel,
  variant = 'primary',
  cancelLabel = 'Cancel',
  busy,
  ok = true,
  onClose,
  onExited,
  onSubmit,
  children,
}) {
  return (
    <Modal show={show} onHide={onClose} onExited={onExited} centered>
      <Form onSubmit={onSubmit} noValidate>
        <Modal.Header closeButton>
          <Modal.Title as="h5">{title}</Modal.Title>
        </Modal.Header>
        <Modal.Body>{children}</Modal.Body>
        <Modal.Footer>
          <Button variant="light" onClick={onClose}>
            {cancelLabel}
          </Button>
          <ProgressButton type="submit" variant={variant} busy={!!busy} ok={ok}>
            {submitLabel}
          </ProgressButton>
        </Modal.Footer>
      </Form>
    </Modal>
  )
}
