import * as React from 'react'
import { ManageRootsModal } from '@app/Mapping/Modal/ManageRootsModal'

export interface APICheckSpecModalProps {
  modalShowState
  setModalShowState
  api
}

export const APICheckSpecModal: React.FunctionComponent<APICheckSpecModalProps> = ({
  modalShowState = false,
  setModalShowState,
  api = null
}) => (
  <ManageRootsModal
    api={api}
    isOpen={modalShowState}
    onClose={() => setModalShowState(false)}
    loadMappingData={() => undefined}
    onRootsChanged={() => undefined}
  />
)
