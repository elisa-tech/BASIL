/// <reference types="cypress" />
import '../support/e2e.js'
import fixtures from '../fixtures/api.json'
import constants from '../fixtures/consts.json'

describe('Root specification operation permissions', () => {
  it('authenticates checking and repairing the selected document root', () => {
    const component = { ...fixtures.first, api: 'Railway source permissions ' + Date.now(), library: 'root-permissions' }
    cy.login_admin()
    cy.get('#btn-add-sw-component').click()
    cy.fill_form_api('0', 'add', component, true, false)
    cy.intercept('POST', '**/apis').as('createRootPermissionComponent')
    cy.get('#btn-modal-api-confirm').click()
    cy.wait('@createRootPermissionComponent').then(({ response }) => {
      cy.visit(constants.app_base_url + '/mapping/' + response.body.id)
    })
    cy.intercept('GET', '**/mapping/roots?*').as('permissionRoots')
    cy.get('#btn-manage-traceability-roots', { timeout: 20000 }).click()
    cy.wait('@permissionRoots').its('response.body').should('have.length', 1)
    cy.intercept('GET', '**/apis/check-specification?*').as('checkRoot')
    cy.intercept('GET', '**/apis/fix-specification-warnings?*').as('repairRoot')
    cy.contains('button', 'Check source').click()
    cy.wait('@checkRoot').then(({ request, response }) => {
      const query = new URL(request.url).searchParams
      expect(query.has('root-id')).to.eq(true)
      expect(query.has('user-id')).to.eq(true)
      expect(query.has('token')).to.eq(true)
      expect(response.statusCode).to.eq(200)
    })
    cy.get('[aria-label="Root specification analysis"]').scrollIntoView().should('be.visible')
    cy.contains('button', 'Repair offsets').click()
    cy.wait('@repairRoot').its('response.statusCode').should('eq', 200)
    cy.wait('@checkRoot').its('response.statusCode').should('eq', 200)
  })
})
