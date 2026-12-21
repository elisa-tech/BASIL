/// <reference types="cypress" />

import '../support/e2e.js'
import fixtures from '../fixtures/api.json'
import constants from '../fixtures/consts.json'

describe('Phase 1 railway roots and versioned safety assertions', () => {
  it('manages a document root, standalone snippet and pinned assertion association', () => {
    const component = {
      ...fixtures.first,
      api: 'Railway braking supervision ' + Date.now(),
      library: 'phase1-railway'
    }
    delete component.raw_specification_url
    let documentId
    let assertionId
    cy.login_admin()
    cy.get('#btn-add-sw-component').click()
    cy.fill_form_api('0', 'add', component, true, false)
    cy.get('#btn-modal-api-confirm').click()
    cy.filter_api_from_dashboard(component)
    cy.get(constants.api.table_listing_id).find('tbody tr').first().find('td').eq(1).invoke('text').then((id) => {
      cy.visit(constants.app_base_url + '/mapping/' + id.trim())
    })
    cy.intercept('GET', '**/mapping/roots?*').as('listRailwayRoots')
    cy.get('#btn-manage-traceability-roots', { timeout: 20000 }).click()
    cy.wait('@listRailwayRoots').its('response.statusCode').should('eq', 200)
    cy.get('#traceability-document-title').type('Railway braking source document')
    cy.get('#traceability-document-url').type(fixtures.first.raw_specification_url)
    cy.intercept('POST', '**/mapping/roots*').as('addRailwayRoot')
    cy.contains('button', 'Add root').click()
    cy.wait('@addRailwayRoot').then(({ response }) => {
      expect(response.statusCode).to.eq(201)
      documentId = response.body.work_item_id
    })
    cy.contains('Current selection: Latest revision').scrollIntoView().should('be.visible')
    cy.contains('button', 'Manage snippets').click()
    cy.get('#traceability-root-snippet-specification', { timeout: 20000 }).invoke('text').then((text) => {
      expect(text.length).to.be.greaterThan(20)
      cy.get('#traceability-root-snippet-text').type(text.slice(0, 20), { parseSpecialCharSequences: false })
    })
    cy.intercept('POST', '**/mapping/roots/snippets*').as('addRailwaySnippet')
    cy.contains('button', 'Add snippet').click()
    cy.wait('@addRailwaySnippet').its('response.statusCode').should('eq', 201)
    cy.contains('button', 'Close snippets').click()
    cy.get('[aria-label="Close"]').last().click()

    cy.get('#btn-safety-assertions').click()
    cy.get('#safety-assertion-classification').clear().type('SIL-4')
    cy.get('#safety-assertion-rationale').type('Emergency braking intervention prevents movement-authority overrun.')
    cy.intercept('POST', '**/safety-assertions?*').as('createRailwayAssertion')
    cy.contains('button', 'Create assertion').click()
    cy.wait('@createRailwayAssertion').then(({ response }) => {
      expect(response.statusCode).to.eq(201)
      assertionId = response.body.id
      cy.get('#assertion-work-type-' + assertionId).select('document')
      cy.get('#assertion-work-id-' + assertionId).type(String(documentId))
      cy.intercept('POST', '**/safety-assertions/' + assertionId + '/work-items?*').as('associateRailwayAssertion')
      cy.get('#assertion-work-id-' + assertionId).closest('form').contains('button', 'Associate').click()
      cy.wait('@associateRailwayAssertion').its('response.statusCode').should('eq', 201)
      cy.contains('p', 'Used by document #' + documentId).should('contain.text', 'assertion v1')
      cy.contains('strong', '#' + assertionId + ' · SIL-4').closest('.pf-v5-u-py-md').contains('button', 'Revise').click()
      cy.get('#safety-assertion-rationale').clear().type('Revised braking assertion requiring independent railway review.')
      cy.contains('button', 'Save new revision').click()
      cy.contains('strong', '#' + assertionId + ' · SIL-4').closest('.pf-v5-u-py-md').within(() => {
        cy.contains('v2').should('be.visible')
        cy.contains('p', 'Used by document #' + documentId).should('contain.text', 'assertion v1')
        cy.contains('button', 'History').click()
        cy.contains('Revision 1').should('contain.text', 'Emergency braking intervention prevents movement-authority overrun.')
        cy.contains('Revision 2').should('be.visible')
        cy.contains('button', 'Remove association').click()
        cy.contains('0 linked work-item revision(s)').should('be.visible')
        cy.contains('button', 'Delete').should('not.be.disabled')
      })
    })
  })
})
