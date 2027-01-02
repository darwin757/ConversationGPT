import React, { useState } from 'react';
import { Button, Modal } from 'react-bootstrap';

/** Show the local demo limits without interrupting a run or changing inputs. */
function DemoInformation() {
  const [isOpen, setIsOpen] = useState(false);

  /** Use the same dismissal path for the header, footer and backdrop. */
  function closeDialog() {
    setIsOpen(false);
  }

  return (
    <>
      <Button variant="info" className="mt-3" onClick={() => setIsOpen(true)}>
        More Info
      </Button>
      <Modal show={isOpen} onHide={closeDialog} aria-labelledby="demo-title">
        <Modal.Header closeButton closeLabel="Dismiss">
          <Modal.Title id="demo-title">How this demo works</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <p>
            The local demo echoes each prompt independently. No AI model sees
            your prompts. Repeating a prompt gives you a separate reply.
          </p>
          <p>
            The browser waits up to 60 seconds for each reply. A failed request
            stops the run and keeps earlier replies visible. Starting again
            replaces them.
          </p>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={closeDialog}>
            Close
          </Button>
        </Modal.Footer>
      </Modal>
    </>
  );
}

export default DemoInformation;
