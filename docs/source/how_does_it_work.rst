.. image:: ../../app/src/app/bgimages/basil_black.svg

How does it works?
=================================

.. toctree::
   :maxdepth: 2
   :caption: Contents:


-------------------
Software Components
-------------------

BASIL home page will show the list of Software Components organized by libraries.
You can move between different libraries and use the search field at the top right of the screen to filter over the proposed list.

.. image:: _static/_images/sw_components.png
  :alt: BASIL Software Components list
  :align: center
  :width: 100%

Add a new Software Component
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

To add a new Software Component click on the **Add Software Component** button at the top right of the screen.
A new window will pop up.

To create a new Software Component you have to fill all mandatory fields and click **Confirm**.

Components start without a reference document. Open the component mapping page and select **Manage Roots**.
Add a document by URL or uploaded file, or search for an existing work item and select its revision.
See :doc:`native_roots` for the 2.0 workflow and mandatory PostgreSQL upgrade.


-----------------
Work Item Mapping
-----------------


Create your first Work Item
^^^^^^^^^^^^^^^^^^^^^^^^^^^

Once you have a software component and at least one configured root, you can create work items and map them to the selected root.
On doing so, click on the Sw Component name you just created.

.. image:: _static/_images/create_work_item_1.png
  :alt: BASIL Create your first Work Item Step 1
  :align: center
  :width: 100%

You will be redirected to another view where you will se on the left side the Specification document.
Let's create a Justification work item.

Select a piece of the Specification document as the following example and click on the kebab menu icon on top of the Specification document section.
Select **Assign a Justification** from the menu.

.. image:: _static/_images/create_work_item_2.png
  :alt: BASIL Create your first Work Item Step 2
  :align: center
  :width: 100%

A modal view will pop up.
Fill the **description** field with the desired justification you want to assign to the selected section and assign a coverage percentage to this work item.

.. image:: _static/_images/create_work_item_3.png
  :alt: BASIL Create your first Work Item Step 3
  :align: center
  :width: 100%

In the **Mapping Section** tab you can check that the selected section of the Specification assigned to the current work item is as you want and you will be able to edit it before creating the work item.

.. image:: _static/_images/create_work_item_4.png
  :alt: BASIL Create your first Work Item Step 4
  :align: center
  :width: 100%

Once you are ready, go back to the **Justification Data** tab and click **Submit**.

Now the Specification document is divided into different sections.
One has a Justification assigned to it, and the other one has no work items assigned.

.. image:: _static/_images/create_work_item_5.png
  :alt: BASIL Create your first Work Item Step 5
  :align: center
  :width: 100%

The same way you can define other work items like Software Requirements, Test Specifications, Test Cases.



Edit an existing Software Component
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

To edit a Software Component, click the **>** symbol on the relative row.
That will expand a view where you will be able edit the Software Component.
On doing so you will be able to see all the modification applied to it along the way.


Check work items against a new version of the Specification
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Open **Manage Roots** and use **Check source** for the desired document root.
The analysis reports current, repairable and unresolved mappings for that root only.
Missing text or multiple possible locations require manual review.

Fork a new version of the Software Component
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

To create a new version of a Software Component you can click the 3 dots menu button under the column action on the row of the desired Software Component.
That will show a contextual menu where you can select **New Version**.
Another view will pop up partially filled with data from the current version.
In that Form you can add the new version value and click **Confirm**.
This copies the component's roots, snippets and mappings while reusing unchanged engineering work items.
Pin root revisions or fork individual work items when changes must remain independent.
Component-level Safety Assertions remain associated with the original component revision.


Fix warnings of work items mapping in a new Software Component version
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Open **Manage Roots** for the component version, select the document root and use **Check source**.
An authorized writer can select **Repair offsets** to move ranges with one unambiguous matching location.
The operation also repairs persistent snippet offsets for that root and preserves the original creator.
It does not repair another root, resolve ambiguous text or approve safety determinations.


Export library data in SPDX format
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

It is possible to export all the information related to a desired library in SPDX (JSON) format clicking the **Export to SPDX** button.
